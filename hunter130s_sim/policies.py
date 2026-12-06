"""Hunter130S ONNX policies and 50 Hz dance references."""

from dataclasses import dataclass
from pathlib import Path

import mujoco as mj
import numpy as np
import onnxruntime as ort
from numpy.typing import NDArray

from .assets import PROJECT_ROOT, DeployAssets

POLICY_DT = 0.02
DANCE_FILES = (
    ("闪身步", "shanshenbu.npz"),
    ("浪子踢球", "langzi_tiqiu.npz"),
    ("狗熊哆嗦毛", "gouxiong_duosuomao.npz"),
    ("摇头晃脑", "yaotou_huangnao.npz"),
    ("迪斯科", "disco.npz"),
    ("Single Ladies", "single_ladies.npz"),
    ("Lush Life", "lush_life.npz"),
    ("Gnarly", "gnarly.npz"),
    ("Midnight Sun", "midnight_sun.npz"),
    ("Woah", "woah.npz"),
    ("曳步舞", "shuffle.npz"),
    ("莎莎舞", "salsa.npz"),
    ("爵士步", "jazz_walk.npz"),
    ("西海岸舞步", "west_coast.npz"),
)


def cpu_session(path: Path) -> ort.InferenceSession:
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    return ort.InferenceSession(
        str(path), sess_options=options, providers=["CPUExecutionProvider"]
    )


def rotation_matrix(quaternion: NDArray) -> NDArray:
    matrix = np.empty(9, dtype=np.float64)
    mj.mju_quat2Mat(matrix, quaternion)
    return matrix.reshape(3, 3)


def yaw_quaternion(rotation: NDArray) -> NDArray:
    half_yaw = 0.5 * np.arctan2(rotation[1, 0], rotation[0, 0])
    return np.array((np.cos(half_yaw), 0.0, 0.0, np.sin(half_yaw)))


class AmpPolicy:
    def __init__(self, assets: DeployAssets):
        config, controller, directory = assets.policy("amp")
        self.names = tuple(config["joint_names"])
        motors = [config["joints"][name] for name in self.names]
        self.stand = np.array([motor["default_position"] for motor in motors])
        self.scale = np.array([motor["action_scale"] for motor in motors])
        self.kp = np.array([motor["kp"] for motor in motors])
        self.kd = np.array([motor["kd"] for motor in motors])
        self.history = np.zeros(
            (config["history_length"], config["frame_size"]), dtype=np.float32
        )
        self.session = cpu_session(directory / controller["policy_path"])
        self.input_name = config["input_name"]
        self.output_name = config["output_name"]
        if config["policy_period_s"] != POLICY_DT or self.history.shape[
            1
        ] != 9 + 3 * len(self.names):
            raise ValueError("Hunter130S AMP 策略的频率或观测结构不匹配")
        self.reset()

    def reset(self) -> None:
        self.actions = np.zeros(len(self.names), dtype=np.float32)
        self.fresh = True

    def target(
        self,
        position: NDArray,
        velocity: NDArray,
        gyro: NDArray,
        gravity: NDArray,
        command: NDArray,
    ) -> NDArray:
        frame = np.concatenate(
            (gyro, gravity, command, position - self.stand, velocity, self.actions)
        )
        if self.fresh:
            self.history[:] = frame
            self.fresh = False
        else:
            self.history[:-1] = self.history[1:]
            self.history[-1] = frame
        (output,) = self.session.run(
            [self.output_name], {self.input_name: self.history.reshape(1, -1)}
        )
        self.actions = output[0]
        return self.stand + self.scale * self.actions


@dataclass(frozen=True)
class DanceClip:
    title: str
    position: NDArray
    velocity: NDArray
    rotation: NDArray

    @property
    def seconds(self) -> float:
        return len(self.position) * POLICY_DT


def load_clip(title: str, path: Path, joints: tuple[str, ...]) -> DanceClip:
    with np.load(path, allow_pickle=False) as motion:
        if (
            motion["fps"].item() != round(1 / POLICY_DT)
            or tuple(motion["joint_names"]) != joints
        ):
            raise ValueError(f"舞蹈的采样率或 Hunter130S 关节顺序不匹配：{path}")
        position = motion["joint_pos"].astype(np.float64)
        velocity = motion["joint_vel"].astype(np.float64)
        quats = motion["root_quat_w"].astype(np.float64)
    if (
        position.ndim != 2
        or position.shape[1] != len(joints)
        or len(position) < 2
        or velocity.shape != position.shape
        or quats.shape != (len(position), 4)
        or not np.isfinite(position).all()
        or not np.isfinite(velocity).all()
        or not np.allclose(np.linalg.norm(quats, axis=1), 1, atol=0.001)
    ):
        raise ValueError(f"舞蹈参考动作包含无效帧：{path}")
    return DanceClip(
        title, position, velocity, np.stack([rotation_matrix(q) for q in quats])
    )


@dataclass
class DancePlan:
    position: NDArray
    velocity: NDArray
    rotation: NDArray
    start: int
    end: int
    index: int = 0

    @property
    def phase(self) -> str:
        if self.index < self.start:
            return "preparing"
        if self.index < self.end:
            return "playing"
        return "returning"

    @property
    def progress(self) -> float:
        return float(
            np.clip(self.index - self.start, 0, self.end - self.start) * POLICY_DT
        )

    def reference(self, offsets: NDArray) -> tuple[NDArray, NDArray, NDArray]:
        indices = np.minimum(self.index + offsets, len(self.position) - 1)
        return self.position[indices], self.velocity[indices], self.rotation[indices]


def transition(
    position: NDArray,
    rotation: NDArray,
    target: NDArray,
    target_rotation: NDArray,
    duration: float,
) -> tuple[NDArray, NDArray, NDArray]:
    frames = round(duration / POLICY_DT)
    weight = np.arange(frames) / frames
    blend = weight * weight * (3 - 2 * weight)
    rate = 6 * weight * (1 - weight) / duration
    delta = target - position
    quaternions = np.empty((2, 4))
    mj.mju_mat2Quat(quaternions[0], rotation.ravel())
    mj.mju_mat2Quat(quaternions[1], target_rotation.ravel())
    angular_delta = np.empty(3)
    mj.mju_subQuat(angular_delta, quaternions[1], quaternions[0])
    rotations = []
    for fraction in blend:
        quat = quaternions[0].copy()
        mj.mju_quatIntegrate(quat, angular_delta, fraction)
        rotations.append(rotation_matrix(quat))
    return position + blend[:, None] * delta, rate[:, None] * delta, np.stack(rotations)


class MimicPolicy:
    def __init__(self, assets: DeployAssets, joint_names: tuple[str, ...]):
        config, controller, directory = assets.policy("mimic")
        count = len(joint_names)
        if (
            tuple(config["joint_names"]) != joint_names
            or config["schema_version"] != 4
            or config["policy_dt"] != POLICY_DT
            or config["input_size"] != 10 + 2 * count
        ):
            raise ValueError(
                "需要与 Hunter130S AMP 关节顺序一致的 GenCoord SuperMimic 策略"
            )
        self.stand = np.array(config["stand_position"])
        self.scale = np.array(config["action_scale"])
        self.kp = np.array(config["kp"])
        self.kd = np.array(config["kd"])
        self.stand_height = float(config["stand_height"])
        self.offsets = (
            np.arange(config["reference_frames"]) * config["reference_stride"]
        )
        self.session = cpu_session(directory / controller["policy_path"])
        self.clips = tuple(
            load_clip(title, PROJECT_ROOT / "assets/dances" / filename, joint_names)
            for title, filename in DANCE_FILES
        )

    def plan(self, clip: DanceClip, position: NDArray, rotation: NDArray) -> DancePlan:
        heading = rotation_matrix(yaw_quaternion(rotation))
        reference_heading = rotation_matrix(yaw_quaternion(clip.rotation[0]))
        aligned = (heading @ reference_heading.T) @ clip.rotation
        enter = transition(position, rotation, clip.position[0], aligned[0], 2.0)
        leave = self.standing_transition(clip.position[-1], aligned[-1])
        paths = tuple(
            np.concatenate(parts)
            for parts in zip(enter, (clip.position, clip.velocity, aligned), leave)
        )
        start = len(enter[0])
        return DancePlan(*paths, start=start, end=start + len(clip.position))

    def standing_transition(
        self, position: NDArray, rotation: NDArray
    ) -> tuple[NDArray, NDArray, NDArray]:
        heading = rotation_matrix(yaw_quaternion(rotation))
        return transition(position, rotation, self.stand, heading, 2.0)

    def target(
        self,
        reference: tuple[NDArray, NDArray, NDArray],
        height: float,
        position: NDArray,
        velocity: NDArray,
        rotation: NDArray,
        linear: NDArray,
        angular: NDArray,
    ) -> NDArray:
        joint_position, joint_velocity, base_rotation = reference
        joint_reference = np.concatenate((joint_position, joint_velocity), axis=1)
        relative_rotation = rotation.T @ base_rotation
        observation = np.concatenate(
            (
                (height,),
                -rotation[2],
                linear,
                angular,
                position,
                velocity,
                joint_reference.ravel(),
                relative_rotation[:, :, :2].ravel(),
            )
        ).astype(np.float32)
        (output,) = self.session.run(["actions"], {"obs": observation[None, :]})
        return self.stand + self.scale * output[0]
