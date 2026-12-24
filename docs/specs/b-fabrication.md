# B. Fabrication and embedded

## B1. First custom PCB (size M)

**Goal:** replace the breadboarded E1 air node with a board you would be happy to leave running.

**Trigger:** E1 has run for two weeks. A layout before that freezes mistakes.

**Scope:** two-layer carrier with a pre-certified MCU module (not a bare chip), USB-C 5 V input, 3.3 V regulator, connectors for SPS30 and SCD41, a tach input for A4, and test points.

**Rules**
- Keep copper, traces and metal out of the module's antenna keepout, with the antenna at the board edge.
- USB-C sink: a separate 5.1 kΩ pulldown on each of CC1 and CC2.
- Place the SCD41 away from the regulator and MCU; self-heating skews its temperature and humidity.
- SPS30: 5 V supply, SEL tied to GND for I2C.
- Break out boot, reset and UART.

**Process:** KiCad schematic → ERC → layout → DRC with the fab's rules → 1:1 paper print with real parts on it → order. In CI (KiCad 8 or later; confirm flags with `--help`):
```bash
kicad-cli sch erc --exit-code-violations air.kicad_sch
kicad-cli pcb drc --exit-code-violations air.kicad_pcb
```

**Acceptance:** clean ERC and DRC; 3.3 V rail within 5% under Wi-Fi load; both sensors read for 72 h with no I2C errors; readings match the breadboard node within sensor tolerance.

---

## B2. Embedded Rust or Zephyr (size M)

**Decision:** Embassy. One toolchain covers the Pico and the nRF52840, and async fits sensor plus radio work. Choose Zephyr instead if the aim is commercial Nordic work, since Nordic's SDK is built on it. Zephyr also supports the Pico, so hardware coverage does not decide it.

**Pins:** `embassy-executor` 0.10.0, `embassy-nrf` 0.11.0, `embassy-rp` 0.10.0. BLE host: `trouble-host` 0.8.0 with the `nrf-sdc` controller. TrouBLE requires stable Rust 1.97 or later. These crates are pre-1.0, so commit `Cargo.lock` and start from an example at a matching release.

**First project:** port the E3 firmware. Milestones: (1) blink on both boards from one workspace, (2) IMU over I2C using its data-ready interrupt, (3) BLE notifications, (4) current draw measured against the Arduino version.

**Hardware need:** an SWD debug probe. Without one you lose `probe-rs` flashing and RTT logs, which are most of the benefit.

**XIAO caveat:** the stock UF2 bootloader sits beside a Nordic SoftDevice, which affects the flash origin in `memory.x` (unverified for your board revision). Flashing over SWD can erase the bootloader; save a copy first.

**Kill criterion:** if milestone 3 stalls after two focused sessions, do the same milestone in Zephyr and compare.

---

## B3. Printed-part FEA (size M)

**Goal:** predict whether a clamp or jaw breaks, and roughly where, before printing it.

**Constraint found:** FreeCAD's CalculiX writer emits a bare `*ELASTIC` card with modulus and Poisson ratio, so materials are [isotropic only](https://github.com/FreeCAD/FreeCAD/blob/main/src/Mod/Fem/femsolver/calculix/write_femelement_material.py). Orthotropic runs mean editing the `.inp` file by hand.

**Method**
1. **Coupons:** print 5 flat and 5 upright tensile bars with your real settings. Measure strength along (`σ_xy`) and across (`σ_z`) the layers with a hanging load or lever. This matters more than mesh detail.
2. **Model:** isotropic, 100% solid. Quadratic tetrahedra (C3D10).
3. **Judge two stresses:** von Mises against `σ_xy`, and tensile stress normal to the layers against `σ_z`. The second usually governs.
4. **Converge:** halve element size until peak stress away from sharp corners changes by less than 5%. Stress at a perfectly sharp internal corner never converges; model the fillet.
5. **Validate:** load three printed parts to failure.

**Acceptance [proposed]:** predicts the break location in 3 of 3 parts and the failure load within ±40%. Until then, design to a safety factor of 3 on `σ_z`.

**Limits:** ignores creep, which matters for a permanently tightened PLA clamp, and sparse infill.

---

## B4. Soft gripper for SO-101 (size S, then M)

**Start with what exists.** SO-ARM100 ships two TPU 95A options: a [drop-in compliant gripper](https://github.com/TheRobotStudio/SO-ARM100/blob/main/Optional/Compliant_Gripper/README.md) with the same outer geometry, and a newer design with a TPU finger on a PLA base that needs no finger supports and two extra M3 screws. Print the newer one first.

**Baseline test:** 10 objects × 10 grasps, rigid versus compliant: small PLA part, thin flat part, purge line, benchy, M3 screw, and so on. Record success, slips and marks.

**Design your own only if** bed clearing fails in a specific way. The likely one is that soft fingers cannot get under a flat part (inferred), which calls for a hybrid: one rigid scraper edge and one compliant finger.

**Bed-clearing sequence:** print finished → bed below release temperature → push sideways to break adhesion → grasp → drop in bin → camera confirms an empty bed → only then allow the next print.

**Acceptance [proposed]:** 20 consecutive clears of a known part, and an empty-bed check that never passes an occupied bed in 50 staged trials.

**Safety:** keep TPU off a hot bed, limit servo torque, and interlock the arm with printer motion.

---

## B5. Klipper resonance tuning (size S)

**Gate:** the printer runs Klipper. If not, skip this; vendor firmware may already include its own compensation.

**Procedure** ([Measuring_Resonances](https://github.com/Klipper3d/klipper/blob/master/docs/Measuring_Resonances.md))
1. Do the mechanics first: belt tension, loose screws, wheels or rails.
2. Wire the ADXL345 over SPI, rigidly mounted. On a bed-slinger, measure X at the toolhead and Y on the bed.
3. Check it: `ACCELEROMETER_QUERY`, then `MEASURE_AXES_NOISE`.
4. `SHAPER_CALIBRATE`, then `SAVE_CONFIG`.
5. Set `max_accel` yourself. Calibration **does not apply** the suggested limit, and that figure is a ceiling, not a recommendation.
6. Print the same ringing tower before and after.

**Script it:** run `TEST_RESONANCES` monthly and after any mechanical change, archive the CSV, and plot peak frequency over time. A drop suggests a loosening belt.

**Acceptance:** residual vibration at or below 5% **[proposed]** for the chosen shaper; ringing visibly reduced on the tower; before-and-after CSVs and photos archived.

**Tradeoff:** stronger shapers smooth fine detail. Cap it with `max_smoothing` if small features suffer.
