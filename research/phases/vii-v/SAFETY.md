# Field safety and research ethics — Phase VII-V

This package cannot make an unsafe test rig safe. Do not operate industrial rotating machinery based solely on instructions from software.

**The laboratory supervisor must authorize the experiment in writing** before any run. Required: manufacturer's ratings and bearing supplier limits, enclosure/shaft guards, accessible emergency stop, current protection and earthing, cooling/temperature checks, staff PPE, appropriate hearing protection, trained supervision, and a planned safe shutdown for abnormal vibration/temperature. Use verified existing fault specimens, not damage creation on an energized or unguarded device. Never run near a machine with exposed moving couplings.

**Sensor electrical hazards:** No bare mains, unknown TTL levels, sensor excitation or unattenuated industrial transducers may be plugged directly into a consumer microphone input. Microphone signal conditioning, IEPE accelerometer power and tachometer isolation must be engineered/validated. The optional live recorder merely saves three conditioned analog channels; `--confirm-conditioned-hardware` is an operator assertion, **not a hardware safety check**.

**Privacy and evidence:** Use pseudonymous operator/verifier IDs; retain raw defect photographs, signatures and lab documents privately subject to institutional requirements. Do not publish sensitive photos or personnel identifiers to a public GitHub repository. Encrypt backups and maintain a restricted-access evidence store. Raw measurements may be subject to the institution's publication and intellectual property rules.

**Scientific integrity:** Never label simulated WAV files or borrowed recordings as original measurements. `is_synthetic=true` must always block field-training eligibility. Preserve failed runs and missing controls as documented exclusions. Report true independent specimens, not repeated windows, as the unit of statistical independence. Measurement QA is not a diagnosis of physical defects.
