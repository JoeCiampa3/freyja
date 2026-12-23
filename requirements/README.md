# Requirements

One `requirement/1` record per file, `req.<segment name>.<quantity>.yaml`: the demand a part is verified against, with no factor or margin (adr-0019 D5). The format and the build's checks are in CONVENTIONS section 8; `fy thread build` checks every file here and lists them in `thread/STATUS.md`.

The upper arm's set (memo 120) is the first. Its actuator-peak record is added later under `rm.v1-upper-arm-actuator-peak-req`, once the actuators that load the upper arm are chosen.
