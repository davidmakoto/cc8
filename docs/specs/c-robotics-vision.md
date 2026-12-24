# C. Robotics and vision

Frames follow REP-103: `base_link` is x forward, y left, z up. Camera optical frames are z forward, x right, y down. If this data or robot belongs to an employer, clear publication (C3) and data use first.

## C1. Multi-camera calibration (size L)

**Goal:** `T_base_cam_i` for all five feeds, with uncertainty, repeatable after a knock.

**Choose by overlap**

| Situation | Tool |
|---|---|
| Neighbouring cameras overlap, forming a connected chain | Kalibr. It needs pairwise overlap, not one view shared by all. |
| Any camera has no overlap | Tag map plus factor graph (below) |

Kalibr is a ROS 1 project with Docker images up to Ubuntu 20.04, so run it in a container and convert bags. The factor graph handles both cases, so prefer it if overlap is patchy.

**Factor graph (GTSAM 4.3.0)**
- **Setup:** 20 or more AprilTags fixed around a room. Drive or carry the rig through it.
- **Variables:** rig pose `T_map_base(t)`, tag poses `T_map_tag_j`, extrinsics `T_base_cam_i`. Intrinsics fixed at first.
- **Factors:** tag-corner reprojection in pixels with a robust loss, and a prior fixing one tag.
- **Scale** comes from measured tag size. Measure the printed tag with calipers.
- **Tie to `base_link`:** cameras alone only fix the rig relative to one camera. Get `T_base_cam_0` from CAD or a surveyed target.
- **Motion:** include rotation about at least two axes. A ground robot turning only in yaw leaves camera height unobservable from motion; the tag map is what supplies it.

**Time sync matters as much as geometry:** at 1 m/s, a 10 ms offset is a 10 mm error. Capture calibration frames while stationary, and measure offsets separately.

**Acceptance [proposed]:** reprojection RMS below 0.5 px on held-out frames; three independent sessions agree within 5 mm and 0.2°; a tag seen by two cameras lands within 10 mm at 3 m.

---

## C2. Tracking and intent (size L)

**Goal:** predict where each pedestrian will be 1 to 3 s ahead, in the map frame, for the planner.

**Stages**
1. **Track per camera.** Use Roboflow `trackers` 2.7.1 (Apache-2.0), which includes `ByteTrackTracker`. BoxMOT is AGPL-3.0; avoid it if the code may ship closed.
2. **Lift to 3D** with depth and C1 extrinsics, then fuse across cameras in the map frame. Compensate for robot motion.
3. **Constant-velocity Kalman baseline.** Predict at 1, 2 and 3 s with covariance.
4. **Add pose cues** (body and head orientation) only if they beat stage 3. Constant velocity is a hard baseline over short horizons.

**Interface:** a list of `{track_id, position [m], velocity [m/s], covariance, age [s], predicted path}` in `map`, at 10 Hz or faster.

**Metrics:** HOTA and ID switches for tracking; average and final displacement error (m) for prediction; calibration, meaning how often the true position falls in the 95% ellipse.

**Acceptance [proposed]:** 95% ellipse coverage between 90% and 98%. The pose model ships only if it cuts 2 s final displacement error by at least 10%, measured mostly on people who stop, start or turn.

**Risk:** intent labels are expensive. Future position is a free label from your own logs; use it.

---

## C3. INT8 on Orin (size M, L if published)

**Question:** where does INT8 lose detections, and is the latency gain worth it on this robot?

**Premises to correct**
- **Compare with FP16, not FP32.** FP16 is what you would otherwise deploy.
- **INT8 is not always faster.** One [forum report](https://forums.developer.nvidia.com/t/tensorrt-model-optimizer-int8-quantization-causes-2-7x-performance-regression-on-jetson-orin-nano-4gb-vit-s-dpt-architecture/357835) shows INT8 2.7× slower than FP16 for a transformer model on Orin Nano.
- **Novelty:** the averages are well studied. Report loss by object size, distance, class and lighting on real robot footage.

**Versions:** JetPack 6.2 ships TensorRT 10.3; JetPack 7.2 supports Orin and ships 10.16.2. Fix one for the whole study.

**Method**
1. Export ONNX and quantize explicitly with NVIDIA ModelOpt (`python -m modelopt.onnx.quantization --quantize_mode int8`). TensorRT has deprecated implicit quantization.
2. Calibrate on **training** images. Never use any of the 3,663-detection evaluation set.
3. Arms: FP16; INT8 post-training; INT8 with sensitive layers left in FP16; quantization-aware training only if those lose too much.
4. Latency: fixed power mode and clocks (`nvpmodel`, `jetson_clocks`), 200 warm-up frames, then at least 2,000 timed. Report p50, p95 and p99, both for inference and end to end. Log power in W and temperature.
5. Accuracy: mAP50-95 and recall at the deployed threshold. Paired bootstrap **over images**, or over clips if frames are consecutive.

**Acceptance:** a table with 95% intervals for every arm, and a deploy decision. Suggested rule **[proposed]**: ship INT8 if p95 end-to-end latency drops at least 20% and person recall drops less than 1 point.

**Risk:** if 3,663 counts boxes rather than images, per-class slices may be too small to conclude anything. Check interval widths before writing.

---

## C4. Gaussian splatting (size M)

**Goal:** a photorealistic scene from ZED recordings, for visuals and as a sim backdrop.

**Pipeline:** capture → sharp-frame selection → poses → train → export. Tools: `nerfstudio` 1.1.5 or `gsplat` 1.5.3 directly.

- **Capture:** slow, overlapping, locked exposure and white balance, several heights. Robot driving footage alone gives narrow viewpoints and poor results off the path.
- **Poses:** start with COLMAP, then try ZED or C1 poses and compare. Seed points from ZED depth.
- **People:** mask them out. They cause artifacts, and it protects bystanders.
- **Sim use:** splats are for rendering only. Build collision geometry separately from fused ZED depth, in the same frame and in metres.

**Acceptance [proposed]:** PSNR of at least 25 dB on held-out frames; five measured distances in the scene within 2%; collision mesh and splat aligned within 5 cm.

---

## C5. Custom Nav2 behavior tree node (size M)

**Goal:** one plugin that changes robot behaviour using C2 output.

**Node:** `IsPedestrianConflict`, a condition node. Returns SUCCESS when any predicted path comes within `clearance` metres of the current path inside `horizon` seconds. The tree then slows, waits or replans.

| Port | Type | Default [proposed] |
|---|---|---|
| `path` | `nav_msgs/Path` | required |
| `horizon` | double, s | 3.0 |
| `clearance` | double, m | 0.8 |
| `max_age` | double, s | 0.5 |

**Stale data:** if tracks are older than `max_age`, return SUCCESS (treat as conflict). Silence must not read as clear.

**Distro difference (checked in source):** Humble includes `behaviortree_cpp_v3/...`; Jazzy includes `behaviortree_cpp/...` (version 4). Both register with `BT_REGISTER_NODES(factory)`, and the library is added to `plugin_lib_names`. Version 4 also changed the XML format, so trees do not move across unmodified.

**Steps:** (1) plugin with unit tests on fixed paths and tracks, (2) tree XML, (3) simulation with scripted pedestrians, (4) robot at low speed with an e-stop operator.

**Acceptance [proposed]:** 50 simulated crossings with no clearance breach; no more than 10% unneeded stops in a no-conflict set; tick under 1 ms.

**Boundary:** this is comfort behaviour, not a safety function. Collision avoidance stays in the independent safety layer.
