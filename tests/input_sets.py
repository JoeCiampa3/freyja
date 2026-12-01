"""
The `inputs` lists of the tests that are skipped on unchanged inputs (tools/testkit, CONVENTIONS section 7).

A list names every repo path the tests that carry it can read: code they import, code that code imports, and data. Completeness is what makes the
skip sound, so these are whole directories, wider than any one test needs. Widen a list when a test starts reading something new. Narrow one only with a recorded proof, in the commit that narrows it, that the test does not read the path removed; never to get more skips without that proof. Files git ignores (the envelope's voxel cache, the processed gait arrays) are not inputs and cannot be listed.

    @pytest.mark.inputs(*ENVELOPE)
"""

# tools/envelope reads the snapshot, the body meshes, its own results and examples, the ANSUR ratios, the model (frames.py, foreign.py, offsets.py through
# sim/scripts) and the check library; the registry reads the CAD components (tools/cad, cad/). tools/fy is not in it: the thread viewer brief's
# Amendment 1 (AF5) recorded, in the commit that split it out, that tests/test_envelope_arm_independence.py and tests/test_envelope_labels.py neither
# import anything under tools/fy nor start a process that runs fy, statically and in a run of each file alone. tests/test_envelope_leg.py does run the
# fy CLI (test_cli_ratios_...), so it carries ENVELOPE_LEG.
ENVELOPE = ("tools/envelope", "tools/cad", "cad", "data/envelope", "data/makehuman", "data/ansur2", "params", "sim/models", "sim/scripts", "checks")
ENVELOPE_LEG = ENVELOPE + ("tools/fy",)

# A simulation run: the runner and solvers, scenarios, controllers and the model under sim/, the snapshot, and the checks a run record quotes.
SIM = ("sim", "params", "checks")

# The shoulder axis search: the script and its inputs and output, the snapshot it reads through the thread's address resolution, and what a
# thread build reads (the library, the records and stamps, the decision records, the model).
SHOULDER = ("analysis/shoulder_axis_search.py", "data/shoulder", "params", "tools/thread", "thread/records", "thread/stamps", "decisions", "sim/models")
