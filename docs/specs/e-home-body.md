# E. Home and body

## E1. Particulate sensing (size S, build-ready)

**Goal:** know when opening the fresh-air intake makes indoor air worse.

**Sensor:** SPS30 over PMS5003. It shares the SCD41's I2C bus without a conflict (0x69 and 0x62) and has a fan-cleaning cycle. Tradeoff: higher price.

**Design flaw to avoid:** one indoor sensor cannot tell intake pollution from cooking. Use one of:
- **Best:** a second SPS30 in the intake stream. Both have the same address, so use a second bus or node.
- **Cheaper:** a public outdoor PM2.5 feed from the nearest station, plus a logged intake on/off state.

**Wiring:** SPS30 VDD to **5 V**, GND, SDA, SCL, and **SEL to GND before power-up** (otherwise it starts in UART mode). Pull-ups to 3.3 V, never 5 V. Keep the bus at 100 kHz. The datasheet recommends UART for cables over 20 cm.

```yaml
# air-node.yaml. Checked with `esphome config`, ESPHome 2026.12.2
esphome:
  name: air-node
esp32:
  board: esp32dev        # change to your board and pins
  framework:
    type: esp-idf
logger:
api:
wifi:
  ssid: !secret wifi_ssid
  password: !secret wifi_password
web_server:
prometheus:              # serves /metrics for A4
i2c:
  sda: GPIO21
  scl: GPIO22
  frequency: 100kHz
sensor:
  - platform: sps30
    address: 0x69
    update_interval: 10s
    pm_2_5:
      name: "PM2.5"
    pm_10_0:
      name: "PM10"
  - platform: scd4x
    address: 0x62
    update_interval: 30s
    co2:
      name: "CO2"
    temperature:
      name: "Air Temperature"
    humidity:
      name: "Air Humidity"
```

**Accuracy limit:** the [datasheet](https://cdn.sparkfun.com/assets/4/e/e/f/8/Sensirion_PM_Sensors_Datasheet_SPS30.pdf) gives ±10 µg/m³ for PM2.5 between 0 and 100 µg/m³. One sensor therefore cannot support a threshold like 15 µg/m³. Correct for the side-by-side offset below, and leave a wide gap between the open and filter thresholds.

**Intake rule [proposed]**, on 10 min averages, offset-corrected:

| CO₂ | Outdoor PM2.5 | Action |
|---|---|---|
| > 1000 ppm | < 15 µg/m³ | open |
| > 1000 ppm | 15 to 35 µg/m³ | within sensor error: follow the nearest reference station |
| > 1000 ppm | > 35 µg/m³ | open through a filter, or run a purifier |
| < 800 ppm | any | close |
| 800 to 1000 ppm | any | hold the current state |

**Checks**
- Run both SPS30s side by side for 24 h and record the offset before separating them.
- Leave the SPS30 powered. Its weekly 10 s fan cleaning runs on a timer that resets at power-off, and readings freeze while it cleans.
- Optical sensors over-read in high humidity. Flag data above 80% RH.
- SCD41 automatic self-calibration assumes regular exposure to fresh air (about 400 ppm). ESPHome leaves it on by default; disable it and calibrate manually if the room never airs out.

**Acceptance:** 7 days with under 1% missing samples; a cooking event and an intake event are both visible and distinguishable; one written conclusion on whether the intake needs a filter.

---

## E2. Thermal imaging (size S)

**Goal:** a ranked list of heat leaks, each confirmed after fixing.

**Limits**
- The camera reads surface temperature, not heat flow. Rank by estimated `Q = U·A·ΔT` [W], not by colour.
- Window glass is opaque to long-wave infrared, so you see the glass surface and reflections, never through it. Direct sunlight coming in is invisible except where it warms a surface, and it may be the largest summer load.
- Bare metal and low-emissivity coatings give false readings. Stick on matte tape and measure that.

**Conditions:** indoor-outdoor difference of at least 10 K held for several hours, no direct sun on the walls, little wind. A cold winter night finds the same leaks as summer heat, with a clearer signal.

**Camera:** borrow or rent first. If buying, aim for 256×192 real sensor pixels and radiometric output. 32×24 modules are too coarse for draught hunting.

**Procedure**
1. Photograph every exterior wall, window edge, door, outlet and vent, with a visible-light photo of each.
2. Repeat with the bathroom or kitchen exhaust fan on. Leaks that grow are air leaks; the rest are conduction. Do not do this with a combustion appliance running.
3. Fix the top three and reshoot under similar conditions.

**Acceptance:** before-and-after images for three fixes, with surface temperatures normalised as `(T_surface − T_out) / (T_in − T_out)`.

---

## E3. Bar-speed tracking (size M)

**Goal:** log mean concentric velocity [m/s] per rep, good enough to track fatigue within a set.

**Gate:** XIAO nRF52840 **Sense** (onboard LSM6DS3TR-C). For the plain board, add an external IMU.

**Algorithm**
1. Sample accelerometer and gyro at 416 Hz, ±8 g **[proposed]**, buffered on the device.
2. Track orientation from the gyro, corrected toward gravity only while still.
3. Rotate acceleration to a z-up world frame and subtract g.
4. Detect stillness before and after each rep.
5. Integrate, then remove the linear drift that makes velocity zero at both still points.

**Why the still points matter:** a 1% accelerometer scale error is about 0.1 m/s² of false acceleration, or 0.1 m/s after one second. Endpoint correction removes a constant error. It fails for touch-and-go reps with no pause, so mark those low-confidence.

**Validation:** film at 120 fps or more, perpendicular to the bar path, with a plate of known diameter for scale. 50 reps, three loads, two lifts. Published results vary: a [2021 review](https://pmc.ncbi.nlm.nih.gov/articles/PMC8038306/) found seven of eight commercial IMU models valid, while a 2020 six-device comparison against motion capture found IMUs less reliable than cable encoders.

**Acceptance [proposed]:** mean velocity bias within ±0.03 m/s and 95% limits within ±0.10 m/s; rep count exact in 95% of sets.

**Hardware notes:** the IMU has its own power pin, P1.08. Disable the internal I2C pull-ups before enabling it, or it can be back-powered and start badly. Mount rigidly on the sleeve side of the collar, where it neither spins nor gets crushed.

---

## E4. Tea extraction (size S)

**Goal:** repeatable ratio, time and temperature effects on strength and yield.

**Correction:** 5 g of leaf in 500 mL at 25% yield gives about **0.25%** dissolved solids. Atago's PAL-COFFEE is specified at ±0.15%, which is ±60% of the reading. Fine for gongfu-strength tea at best; useless for western brewing. Brix readings also assume sucrose and need a tea-specific conversion.

**Method: dry and weigh.** Filter the tea, weigh about 100 g into a tared dish, dry at about 105 °C to constant mass, reweigh.
- 100 g at 0.25% leaves 0.25 g. A 0.01 g scale gives about ±4% resolution; a 0.001 g scale about ±0.4%.
- Run a plain-water blank and subtract it. Tap water minerals alone can be 0.02 to 0.04%.

`strength = m_dry / m_sample`  `yield = strength × m_beverage / m_leaf`

**Experiment:** one tea, one water. 2³ factorial: ratio (1:50, 1:100), time (2, 5 min), temperature (80, 95 °C), two replicates, random order: 16 brews. Taste each blind before seeing its number.

**Acceptance:** replicates agree within 10%; main effects reported with intervals; one brew chosen because it tastes better. Yield is not the goal in itself.

**Buy a refractometer only if** drying becomes the bottleneck, and then one with a stated accuracy near ±0.02%, checked against the drying method.

---

## E5. CrowBox (size L)

**Goal:** wild crows operate a feeder voluntarily, with data on each training stage.

**Build the official v3** from [thecrowbox.com](https://thecrowbox.com/). It is open source, with assembly videos, camera plugins and configurable training stages. The home page says under USD 100; the FAQ says 200 to 300+, probably for the older version (inferred). Do not design your own box first.

**Stages** (names are the project's; advance on behaviour, not on a calendar)

| Stage | Machine does | Advance when [proposed] |
|---|---|---|
| 0, added here | No machine. Food at a fixed place and time. | crows arrive on 5 of 7 days |
| 1 Discovery and free feeding | Food always available | they feed from it on 5 of 7 days |
| 2 Food on landing | A landing opens the food | landings continue despite the motion |
| 3 Food on deposit, coins provided | Training coins are supplied; a deposit pays | 10 self-triggered rewards in a day |
| 4 Food on coin deposit | Birds must find coins themselves | open-ended |

**Expectation:** the project reports success with **captive** crows and presents wild corvids as the open experiment. Its FAQ says training can take a very long time.

**Tokens:** the sensor needs flat, round, conductive metal, such as coins or washers. Other items need a new sensor.

**Add-ons worth your time:** a camera, and a log of every event with timestamp and image.

**Welfare and law**
- Never enclose a bird. US federal law protects crows from capture and possession without a permit; offering food is generally allowed, but city, park and lease rules vary. **Check yours before stage 0.**
- Unsalted food only. Small portions, cleaned often, taken in at night to avoid rats. Stop if you see sick birds.
- Limit hatch force so it cannot trap a beak or foot, and make it fail open.
- No sharp-edged tokens, and none small enough to swallow.

**Acceptance:** a stage 2 week with at least 95% of landings logged and no injuries. Reaching stage 4 is the birds' choice, not a project failure.
