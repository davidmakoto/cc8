# Project specs

Draft v0.1, 2026-12-24. 26 specs in six files, one per thread. IDs are stable; reference them in commits.

| File | Specs |
|---|---|
| [a-local-ai.md](a-local-ai.md) | A1 grammar-constrained decoding · A2 voice loop · A3 vault retrieval · A4 GPU telemetry |
| [b-fabrication.md](b-fabrication.md) | B1 custom PCB · B2 embedded Rust/Zephyr · B3 printed-part FEA · B4 soft gripper · B5 resonance tuning |
| [c-robotics-vision.md](c-robotics-vision.md) | C1 multi-camera calibration · C2 tracking and intent · C3 INT8 study · C4 Gaussian splatting · C5 behavior trees |
| [d-neuro.md](d-neuro.md) | D1 event cameras · D2 OpenWorm |
| [e-home-body.md](e-home-body.md) | E1 particulates · E2 thermal imaging · E3 bar speed · E4 extraction · E5 CrowBox |
| [f-games-security-language-markets.md](f-games-security-language-markets.md) | F1 Warcraft III map · F2 CTF and hardening · F3 boids · F4 sentence mining · F5 options pricing |

## Conventions

- **Depth:** A1, A4 and E1 are ready to build. The rest fix scope, method and acceptance, and need their open questions answered first.
- **Tags:** (inferred) = reasoned, not checked. (unverified) = recalled, check before relying on it. **[proposed]** = a target chosen here, not a published figure; change it freely.
- **Versions** were read from PyPI, crates.io or upstream docs on 2026-12-24. Pin them in each project's lockfile.
- **Units:** SI, plus °C. Transforms are written `T_a_b`: maps a point in frame b to frame a.
- **Done** means every acceptance line has a logged result, pass or fail.
- **Size:** S = parts and config only. M = one new program or build. L = several coupled parts, or a data collection campaign.

## Changes to the original list

Checking the ideas turned up points that alter scope:

| ID | Original claim | Finding |
|---|---|---|
| A1 | Grammar forces valid JSON | Only if generation finishes. Hitting the token limit truncates it. Values can still be wrong, and the schema is not shown to the model. |
| A4 | Fan data validates the shrouds | The exporter omits fan metrics on passively cooled GPUs, so a shroud fan needs its own tachometer. Raw temperature also proves nothing without power and inlet temperature. |
| B4 | Design TPU fingers | SO-ARM100 already publishes two TPU 95A designs. Print and test those first. |
| B5 | Klipper tuning | Applies only if the printer runs Klipper. |
| C3 | Publishable study | INT8 can be slower than FP16 on Orin, and generic latency-versus-accuracy is well covered. The novelty has to come from the error analysis. |
| C4 | Splats as sim assets | Splats have no collision geometry. A separate mesh is required. |
| E1 | One sensor shows imported pollution | One indoor sensor cannot separate intake from cooking. It needs an outdoor reference. The SPS30 is also only good to ±10 µg/m³. |
| E2 | Camera finds where heat enters | It shows surface temperature, not flux, and cannot see sunlight entering through glass. |
| E4 | Refractometer measures tea | Tea is around 0.25% dissolved solids; a ±0.15% instrument is useless there. Drying and weighing is better and cheaper. |
| F5 | Black-Scholes, then backtest | SPY options are American-style, so plain Black-Scholes does not apply. SPX is European. |

## Order

1. **Now:** A1, E1, A4. Each is size S or M and improves something already running. E1 and A4 share one Prometheus.
2. **Next, if the gate passes:** B5 (printer runs Klipper), B4 (print the existing design), E2 (borrow a camera on a cold day), E4 (scale only), F2.
3. **Foundation for the robot:** C1, then C2, then C5. C3 can run in parallel.
4. **After a trigger:** B1 once E1 has run on a breadboard for two weeks. B2 with E3. A2 and A3 after A1.
5. **Open-ended:** C4, D1, D2, E5, F1, F3, F4, F5. Pick by interest; nothing depends on them.

Thermal imaging moved out of the first group: it needs a large indoor-outdoor temperature difference and a camera purchase, so weather gates it.

```
A1 -> A2 (intent JSON)          C1 -> C2 -> C5 (pedestrian condition node)
A1 -> A3 (cited answers)        C1 -> C4 (camera poses)
A4 <-> E1 (shared Prometheus)   E1 -> B1 (first board)
E3 -> B2 (first firmware)       B3 -> B4 (jaw stress)
D2 -> fly model                 D1 -> LIF models
```

## Questions that change a spec

1. **Rodney:** OS, GPU model(s), and are they passively cooled? (A1, A2, A4, F2)
2. **Printer:** model and firmware? (B3, B5)
3. **Five feeds:** which cameras, which are ZED, do neighbours overlap, are they hardware-synchronised? (C1, C2, C4)
4. **3,663 detections:** images or boxes, how many classes, was any of it used in training? (C3)
5. **Orin:** module, JetPack version, ROS 2 distro? (C3, C5)
6. **XIAO nRF52840:** Sense or plain? (B2, E3)
7. **SCD41 node:** which MCU and firmware today? (E1, B1)
8. **Fishing game:** engine and language? (F3)
