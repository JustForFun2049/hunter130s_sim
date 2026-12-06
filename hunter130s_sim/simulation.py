"""Advance the free-base robot in MuJoCo without a ROS or hardware process."""

from dataclasses import dataclass

import mujoco as mj
import numpy as np
from numpy.typing import NDArray

from .assets import DeployAssets, load_model
from .mocap import MocapTracking
from .policies import (
    POLICY_DT,
    AmpPolicy,
    DancePlan,
    MimicPolicy,
    rotation_matrix,
    transition,
    yaw_quaternion,
)
from .rebocap import PoseFrame

PULL_STIFFNESS = 200.0  # N/m
PULL_DAMPING = 12.0  # N·s/m
MAX_PULL_FORCE = 110.0  # N


@dataclass
class Pull:
    body: int
    local_point: NDArray
    target_xy: NDArray


class Simulation:
    def __init__(self, assets: DeployAssets):
        self.amp = AmpPolicy(assets)
        self.mimic = MimicPolicy(assets, self.amp.names)
        self.model = load_model(assets, self.amp.names)
        self.data = mj.MjData(self.model)
        self.pelvis = self.model.body("pelvis").id
        base = self.model.joint("floating_base_joint").id
        root_index = self.model.jnt_qposadr[base]
        self.root = self.data.qpos[root_index : root_index + 7]
        self.joints = np.array([self.model.joint(name).id for name in self.amp.names])
        self.qpos = self.model.jnt_qposadr[self.joints]
        self.qvel = self.model.jnt_dofadr[self.joints]
        self.actuators = [self.model.actuator(name).id for name in self.amp.names]
        self.rotation = self.data.xmat[self.pelvis].reshape(3, 3)
        self.angular_velocity = self.data.sensor("imu_ang_vel").data
        self.linear_velocity = self.data.sensor("imu_lin_vel").data
        self.steps = round(POLICY_DT / self.model.opt.timestep)
        self.command = np.zeros(3)
        self.recoveries = 0
        self.dance: DancePlan | None = None
        self.mocap: MocapTracking | None = None
        self.mocap_return: DancePlan | None = None
        self.pull: Pull | None = None
        self.pull_force = np.zeros(3)
        self.pull_strength = 0.0
        self.peak_pull_strength = 0.0
        self.pull_jacobian = np.empty((3, self.model.nv))
        self.reset()

    def set_gains(self, kp: NDArray, kd: NDArray) -> None:
        self.model.actuator_gainprm[self.actuators, 0] = kp
        self.model.actuator_biasprm[self.actuators, 1] = -kp
        self.model.actuator_biasprm[self.actuators, 2] = -kd

    def reset(
        self, xy=(0.0, 0.0), orientation=(1.0, 0.0, 0.0, 0.0), *, keep_time=False
    ) -> None:
        timestamp = self.data.time
        self.end_pull()
        if not keep_time:
            self.peak_pull_strength = 0.0
        mj.mj_resetData(self.model, self.data)
        if keep_time:
            self.data.time = timestamp
        self.root[:2] = xy
        self.root[2] = self.mimic.stand_height
        self.root[3:] = orientation
        self.data.qpos[self.qpos] = self.amp.stand
        self.data.ctrl[self.actuators] = self.amp.stand
        self.clear_motion()
        mj.mj_forward(self.model, self.data)

    def clear_motion(self) -> None:
        self.dance = None
        self.mocap = None
        self.mocap_return = None
        self.command.fill(0)
        self.amp.reset()
        self.set_gains(self.amp.kp, self.amp.kd)

    def play_dance(self, index: int) -> None:
        self.mocap = None
        self.mocap_return = None
        self.dance = self.mimic.plan(
            self.mimic.clips[index], self.data.qpos[self.qpos], self.rotation
        )
        self.set_gains(self.mimic.kp, self.mimic.kd)

    def stop_dance(self) -> None:
        if self.dance is not None and self.dance.phase != "returning":
            paths = self.mimic.standing_transition(
                self.data.qpos[self.qpos], self.rotation
            )
            self.dance = DancePlan(*paths, start=0, end=0)

    def start_mocap(self, neutral: PoseFrame) -> None:
        self.mocap = MocapTracking(
            self.model,
            self.joints,
            self.data.qpos[self.qpos],
            self.rotation,
            neutral,
            self.mimic.offsets,
        )
        self.dance = None
        self.mocap_return = None
        self.set_gains(self.mimic.kp, self.mimic.kd)

    def stop_mocap(self) -> None:
        tracking = self.mocap
        if tracking is not None:
            self.mocap = None
            current_heading = rotation_matrix(yaw_quaternion(self.rotation))
            standing_heading = rotation_matrix(yaw_quaternion(tracking.stand_rotation))
            standing_rotation = (
                current_heading @ standing_heading.T @ tracking.stand_rotation
            )
            paths = transition(
                self.data.qpos[self.qpos],
                self.rotation,
                tracking.stand,
                standing_rotation,
                2.0,
            )
            self.mocap_return = DancePlan(*paths, start=0, end=0)

    def start_pull(self, body: int, point: NDArray) -> None:
        self.end_pull()
        local = self.data.xmat[body].reshape(3, 3).T @ (point - self.data.xpos[body])
        self.pull = Pull(body, local, point[:2].copy())
        self.peak_pull_strength = 0.0

    def move_pull(self, delta_xy: NDArray) -> None:
        if self.pull is not None:
            self.pull.target_xy += delta_xy

    def end_pull(self) -> None:
        if self.pull is not None:
            self.data.xfrc_applied[self.pull.body] = 0.0
            self.pull = None
        self.pull_force.fill(0)
        self.pull_strength = 0.0

    def pull_point(self) -> NDArray | None:
        if self.pull is None:
            return None
        body = self.pull.body
        return (
            self.data.xpos[body]
            + self.data.xmat[body].reshape(3, 3) @ self.pull.local_point
        )

    def apply_pull(self) -> None:
        if self.pull is None:
            return
        point = self.pull_point()
        body = self.pull.body
        mj.mj_jac(self.model, self.data, self.pull_jacobian, None, point, body)
        velocity_xy = self.pull_jacobian[:2] @ self.data.qvel
        self.pull_force[:2] = (
            PULL_STIFFNESS * (self.pull.target_xy - point[:2])
            - PULL_DAMPING * velocity_xy
        )
        magnitude = float(np.linalg.norm(self.pull_force))
        if magnitude > MAX_PULL_FORCE:
            self.pull_force *= MAX_PULL_FORCE / magnitude
        self.pull_strength = min(magnitude, MAX_PULL_FORCE)
        self.peak_pull_strength = max(self.peak_pull_strength, self.pull_strength)

        # xfrc_applied is expressed at the center of mass. Add the moment of the
        # force about that point so the pull acts at the selected surface point.
        wrench = self.data.xfrc_applied[body]
        wrench[:3] = self.pull_force
        wrench[3:] = np.cross(point - self.data.xipos[body], self.pull_force)

    def step(
        self,
        command: NDArray,
        frame: PoseFrame | None = None,
        *,
        now: float | None = None,
    ) -> None:
        if frame is None:
            self.stop_mocap()
        plan = self.dance or self.mocap_return
        reference = None
        if self.mocap is not None and frame is not None:
            reference = self.mocap.reference(
                frame, frame.received_at if now is None else now
            )
        elif plan is not None:
            reference = plan.reference(self.mimic.offsets)
            plan.index += 1

        position, velocity = self.data.qpos[self.qpos], self.data.qvel[self.qvel]
        if reference is None:
            self.command += np.clip(
                command - self.command, (-0.06, -0.05, -0.09), (0.06, 0.05, 0.09)
            )
            target = self.amp.target(
                position,
                velocity,
                self.angular_velocity,
                -self.rotation[2],
                self.command,
            )
        else:
            target = self.mimic.target(
                reference,
                self.root[2],
                position,
                velocity,
                self.rotation,
                self.linear_velocity,
                self.angular_velocity,
            )
            if self.mocap is not None:
                self.mocap.apply_arm_targets(self.data, self.mimic.kp, target)

        if np.isfinite(target).all():
            self.data.ctrl[self.actuators] = target
            self.apply_pull()
            mj.mj_step(self.model, self.data, nstep=self.steps)
            mj.mj_forward(self.model, self.data)
            if self.root[2] >= 0.36 and self.rotation[2, 2] >= 0.43:
                if plan is not None and plan.index >= len(plan.position):
                    self.clear_motion()
                return

        xy = np.nan_to_num(self.root[:2].copy(), posinf=0.0, neginf=0.0)
        self.reset(xy, yaw_quaternion(self.rotation), keep_time=True)
        self.recoveries += 1
