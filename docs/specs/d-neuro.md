# D. Neuroscience

## D1. Event cameras, simulated first (size M)

**Goal:** drive your LIF models with event-camera data without buying a sensor.

**Phase 1, no hardware**
- **Dataset:** DVS128 Gesture through `tonic` 1.7.0 (GPL-3.0).
- **Your own video:** [`v2e`](https://github.com/SensorsINI/v2e) turns ordinary video into events and writes AEDAT-4 by default, HDF5 with `--dvs_h5`. It wants a CUDA GPU.
- **Model:** event stream (x, y, t, polarity) → LIF layer → readout. `brian2` 2.11.0 needs Python 3.13 or later; use a GPU spiking library if training is slow.

**Experiment that justifies events:** a looming or fast-motion stimulus. Compare LIF on events against a frame baseline at 30 fps on detection latency (ms) and operation count. A fly-style looming detector ties this to your connectome work.

**Acceptance:** latency and accuracy curves for both, over at least three stimulus speeds. State clearly that simulated events inherit the source video's frame-rate limits.

**Buy hardware only if** phase 1 shows an advantage that synthetic data cannot settle.

---

## D2. OpenWorm as a test bed (size M)

**Goal:** test simulation ideas on 302 neurons before spending compute on the fly (139,255 neurons in FlyWire).

**Tool:** [`c302`](https://github.com/openworm/c302) generates NeuroML networks from *C. elegans* connectivity at several levels of detail. Its README says owmeta does not support Python newer than 3.10 on Windows; on Linux, start with 3.10 as well (inferred). Examples also need Java and Graphviz.

**What does and does not transfer**
- **Transfers:** pipeline, data formats, parameter sweeps, lesion methods, stability checks.
- **Does not transfer:** dynamics. Most *C. elegans* neurons signal with graded potentials rather than spikes, and gap junctions matter a lot. A plain LIF worm is a software test, not a biological model.

**Steps**
1. Run a stock c302 example and match its reference output.
2. Load the same connectivity into your own simulator.
3. Compare the two on one stimulus.
4. Remove one neuron class with a known effect (for example the AVA command interneurons, tied to backward movement) and check the direction of change.
5. Shuffle the connectivity, keeping degree. If results survive the shuffle, the wiring is not what produces them.

**Acceptance:** steps 1 to 5 run from one command with a fixed seed, and the same harness accepts the fly network by changing only the config.
