# Source extract files (`package/data/sources/*.yaml`)

One YAML file per reader. Every number the package uses from a publication is one entry here; scripts read these files and type no
published number themselves.

```yaml
schema: cfrp-source-extract/1
reader: <file stem>
sources:
  - key: <short key, e.g. ncamp-im7-8552-sar>
    title: <title as printed>
    report: <report or journal reference as printed>
    year: <year>
    url: <the url fetched>
    access: fetch-summary        # read through a summarising fetch, not from the raw file
    notes: <one line, e.g. cure process, product form>
entries:
  - id: <source key>.<quantity>.<condition>      # unique
    source: <source key>
    quantity: <what it is, plain words>
    layup: <stacking sequence or ply percentages 0/45/90, or 'lamina', or 'random chips'>
    condition: <RTD, ETW, ...; specimen width, hole diameter, thickness, R ratio where they apply>
    statistic: <mean | B-basis | B-estimate | CV | n | single | curve-fit constant | from-figure>
    value: <number as printed>
    unit: <unit as printed, e.g. ksi, Msi, MPa, %>
    value_si: <the same in MPa, GPa, mm or a plain fraction>
    where: <table or figure number, page>
    confirmed_twice: <true if a second, separately worded fetch returned the same number; else false>
    note: <anything a reader must know: normalized or as measured, garbled table, conflict in the source>
```

Rules: a number is entered as printed, never rounded or converted in `value`; conversions go in `value_si` (1 ksi = 6.894757 MPa,
1 Msi = 6.894757 GPa, 1 in = 25.4 mm). A number that could not be read is not entered; the gap is listed under a top-level `gaps:` list
with what was tried. A number read from a plot is `statistic: from-figure`. Conflicts inside a source are entered as two entries with
the conflict in `note`.
