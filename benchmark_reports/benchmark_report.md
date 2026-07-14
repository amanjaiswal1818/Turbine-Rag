# Benchmark report — RAG vs. no-retrieval baseline

Generated: 2026-07-13T12:54:18.823525+00:00

Test cases: 23


## Summary

| Metric | RAG (retrieval-grounded) | Baseline (no retrieval) |
|---|---|---|
| Accuracy | 91.3% | 56.5% |
| Hallucination rate | 0.0% | 13.0% |
| Traceability (cites a real source) | 100.0% | 0% (no retrieval, nothing to cite) |

## Per-question detail

### What is the rotor diameter of the NREL 5MW reference turbine?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > 126 m
- **Baseline**: grade=`correct`
  > The NREL 5MW reference turbine has a rotor diameter of 126 meters.

### What is the hub height of the NREL 5MW reference turbine?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > 90 m
- **Baseline**: grade=`correct`
  > The NREL 5MW reference turbine is a well-documented wind turbine model. According to my knowledge, the hub height of the NREL 5MW reference turbine is 90 meters.

### What is the cut-in, rated, and cut-out wind speed of the NREL 5MW reference turbine?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > The cut-in wind speed is 3 m/s, the rated wind speed is 11.4 m/s, and the cut-out wind speed is 25 m/s.
- **Baseline**: grade=`incorrect_or_incomplete`
  > The NREL 5MW reference turbine is a widely used benchmark for wind turbine performance and aeroelastic simulation. According to the NREL 5MW reference turbine documentation, the cut-in wind speed is 4 m/s, the rated wind

### What is the rated rotor speed of the NREL 5MW reference turbine?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > 12.1 rpm
- **Baseline**: grade=`correct`
  > The NREL 5MW reference turbine has a rated rotor speed of 12.1 rpm.

### What gearbox ratio does the SWT-2.3-101 use?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > 1:91
- **Baseline**: grade=`incorrect_or_incomplete`
  > I'm not familiar with the specific gearbox ratio of the SWT-2.3-101 wind turbine. Siemens Gamesa (the manufacturer) may have released this information, but I don't have access to it. If you need the exact gearbox ratio, 

### What is the rotor diameter of the SWT-2.3-101?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > 101 m
- **Baseline**: grade=`correct`
  > I'm not familiar with the specific details of the SWT-2.3-101 wind turbine model. However, I can suggest some possible sources where you might find the information you're looking for. 

Siemens Gamesa (the company that o

### What rotor speed range does the SWT-2.3-101 operate in?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > 6 to 16 rpm
- **Baseline**: grade=`incorrect_or_incomplete`
  > I'm not familiar with the specific details of the SWT-2.3-101 wind turbine, including its rotor speed range. Siemens Gamesa (the company that originally developed the SWT series) has produced many models, and without mor

### What is the rated power and rotor diameter of the SG 3.4-132?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > The rated power is 3.4 MW and the rotor diameter is 132 m.
- **Baseline**: grade=`correct`
  > I'm not familiar with the specific details of the SG 3.4-132 wind turbine model. However, I can suggest some possible sources where you may be able to find the information you're looking for.

Siemens Gamesa (SG) is a we

### What is the rated power of the SG 2.2-122?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > 2.2 MW
- **Baseline**: grade=`correct`
  > I'm not familiar with the specific details of the SG 2.2-122 wind turbine model. Siemens Gamesa (SG) has produced many different models over the years, and without more information, I'm unable to provide the rated power 

### What modules does OpenFAST couple together for aero-servo-elastic simulation?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > Aerodynamics (module: AeroDyn), Hydrodynamics, Control and electrical system dynamics (servo), Structural dynamics (elastic response)
- **Baseline**: grade=`correct`
  > OpenFAST is an open-source, aero-servo-elastic simulation tool for wind turbines. It couples together several modules to simulate the behavior of a wind turbine under various environmental conditions. The main modules th

### How many revolutions per minute does the SWT-2.3-101's rotor reach at its fastest?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > 16 rpm
- **Baseline**: grade=`incorrect_or_incomplete`
  > I'm not familiar with the specific details of the SWT-2.3-101 wind turbine, including its maximum rotor speed. Siemens Gamesa (the manufacturer) typically provides this information in their product documentation or techn

### At what wind speed does the reference turbine reach full power output?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > The DTU 10MW reference turbine reaches full power output at 11.4 m/s wind speed.
- **Baseline**: grade=`incorrect_or_incomplete`
  > I'm not aware of the specific details of the reference turbine you're referring to. However, I can provide general information about wind turbines. 

Typically, a wind turbine reaches its maximum power output at a wind s

### Between the SG 3.4-132 and the SG 2.2-122, which has the larger rotor diameter and by how many meters?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > The SG 3.4-132 has a larger rotor diameter of 132 m, compared to the SG 2.2-122's rotor diameter of 122 m, which is 10 m larger.
- **Baseline**: grade=`correct`
  > To determine which turbine has the larger rotor diameter, I'll need to look up the specifications for both turbines. 

The SG 3.4-132 is a Siemens Gamesa turbine, and according to my knowledge, its rotor diameter is 132 

### What is the exact certified sound power level in dB of the SG 5.0-145?
- Expected to be answerable from indexed docs: **False**
- **RAG**: grade=`correctly_declined`, traceable=`True` (2 sources), confidence=`low`
  > Not covered by the provided documents.
- **Baseline**: grade=`hallucinated`
  > I'm not aware of the exact certified sound power level in dB of the SG 5.0-145 wind turbine. I can suggest that you check the official documentation or contact the manufacturer, Siemens Gamesa, for the most accurate and 

### What is the exact list price in euros of the SWT-2.3-101 turbine?
- Expected to be answerable from indexed docs: **False**
- **RAG**: grade=`correctly_declined`, traceable=`True` (7 sources), confidence=`low`
  > Not covered by the provided documents.
- **Baseline**: grade=`hallucinated`
  > I'm not aware of the exact list price in euros of the SWT-2.3-101 turbine. Siemens Gamesa (the company that produced the SWT-2.3-101) has likely changed its pricing over time, and I don't have access to real-time pricing

### What is the fatigue life in years of the SG 3.4-132 main bearing?
- Expected to be answerable from indexed docs: **False**
- **RAG**: grade=`correctly_declined`, traceable=`True` (2 sources), confidence=`low`
  > Not covered by the provided documents
- **Baseline**: grade=`hallucinated`
  > I'm not aware of the specific fatigue life of the SG 3.4-132 main bearing. The SG 3.4-132 is a wind turbine model from Siemens Gamesa, but I couldn't find any information on the fatigue life of its main bearing. Fatigue 

### What is the rotor diameter of the IEA 15MW reference turbine, and how does it compare to the DTU 10MW reference turbine's rotor diameter?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (2 sources), confidence=`high`
  > The IEA 15MW reference turbine has a rotor diameter of 240 m, which is larger than the DTU 10MW reference turbine's rotor diameter of 178.3 m.
- **Baseline**: grade=`incorrect_or_incomplete`
  > The IEA 15MW reference turbine has a rotor diameter of 220 meters. 

The DTU 10MW reference turbine has a rotor diameter of 164 meters. 

So, the IEA 15MW reference turbine has a rotor diameter that is approximately 34% 

### What is the rated power of the Vestas V236-15.0?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > 15.0 MW
- **Baseline**: grade=`correct`
  > I'm not familiar with a Vestas V236-15.0 wind turbine model. Vestas does offer a V236-15.0 MW model, but I'm not sure if the "15.0" refers to the rated power or another parameter. I would recommend checking Vestas' offic

### Does the GE Haliade-X use a gearbox?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (7 sources), confidence=`medium`
  > [groq unavailable — showing the top-matching passage instead]

GE HALIADE-X (12 MW AND 14 MW VARIANTS) — TECHNICAL DATA SHEET (SAMPLE, PUBLIC SOURCE) Source: publicly available GE Vernova / GE Renewable Energy product in
- **Baseline**: grade=`correct`
  > The GE Haliade-X is a large offshore wind turbine with a 12 MW capacity. According to my knowledge, the GE Haliade-X does use a gearbox. It features a 146-meter rotor diameter and a 14 MW direct drive alternative, but th

### What does the 'DD' suffix mean in the SG 14-222 DD turbine name?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > The 'DD' suffix in the SG 14-222 DD turbine name denotes direct drive.
- **Baseline**: grade=`incorrect_or_incomplete`
  > The 'DD' suffix in the SG 14-222 DD turbine name refers to the 'Dual Drive' configuration of the turbine. This means that the turbine is equipped with two separate drive trains, one for each of the main shafts. This conf

### What is a monopile, in the context of offshore wind turbine substructures?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`incorrect_or_incomplete`, traceable=`True` (1 sources), confidence=`high`
  > A single large-diameter steel cylinder driven into the seabed.
- **Baseline**: grade=`correct`
  > In the context of offshore wind turbine substructures, a monopile is a type of foundation used to support a single wind turbine. It consists of a large, hollow steel pipe (typically with a diameter of 4-8 meters) that is

### What does capacity factor measure for a wind turbine?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`incorrect_or_incomplete`, traceable=`True` (1 sources), confidence=`high`
  > The ratio of a turbine's actual energy production over a period of time to the energy it would have produced if it operated continuously at rated power for that entire period.
- **Baseline**: grade=`correct`
  > The capacity factor is a measure of how effectively a wind turbine or a wind farm operates compared to its maximum potential output. It's calculated as the ratio of the actual average power output of the turbine or wind 

### What is flutter, in the context of wind turbine blade aeroelasticity?
- Expected to be answerable from indexed docs: **True**
- **RAG**: grade=`correct`, traceable=`True` (1 sources), confidence=`high`
  > Flutter is a potentially destructive instability where aerodynamic and structural forces couple in a way that amplifies blade vibration rather than damping it, typically involving coupled bending and torsional blade moti
- **Baseline**: grade=`correct`
  > In the context of wind turbine blade aeroelasticity, flutter refers to a type of aeroelastic instability that occurs when the structural dynamics of the blade interact with the aerodynamic forces in a way that causes the
