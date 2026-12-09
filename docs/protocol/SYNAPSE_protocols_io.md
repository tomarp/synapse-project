---
title: "SYNAPSE protocol — protocols.io copy sheet"
---

# How to use this sheet

This sheet contains the complete protocol in the order of the protocols.io editor: the **Description** tab, the
**Guidelines & Warnings** tab, the **Materials** tab, the **Steps** tab, then the **References**, **Acknowledgements** and
**Troubleshooting** tabs. Each heading of the form **▸ Field name** is one field in the editor: copy the text below it
into that field. The order of the fields inside a tab can differ slightly from this sheet; the field names are the same.

**Steps.** In the Steps tab, create the sections A–L in order (*Insert section*). For each section, paste its numbered
steps with *Paste from a text file* → *Each number is a step*, or type them one by one. Text marked **Note (2025)**
records what was done during data collection in 2025 where it departed from the recommended procedure; text marked
**Recommendation** states what to do in a replication. Both can stay in the step text or be moved into a *Note*
component. Text marked **Expected result** goes into an *Expected result* component of that step.

Do not add the protocol DOI yourself: protocols.io assigns it on publication (reserved:
10.17504/protocols.io.m7vznm25rvx1/v1).

---

# 1 · Description tab

## ▸ Title

Multimodal assessment of cognitive performance, physiology and perceived indoor environment under warm and cool LED lighting and urban soundscapes (SYNAPSE)

## ▸ Authors

Add in this order, each with ORCID and affiliation(s):

1. Puneet Tomar — ORCID 0000-0002-5168-5471 — Environmental Applied Physics Lab at CIRIAF, Department of Engineering, University of Perugia, Perugia, Italy; Department of Environmental and Resource Engineering, Technical University of Denmark, Kongens Lyngby, Denmark
2. Tanmay Dave — ORCID 0009-0004-1255-9140 — Department of Environmental and Resource Engineering, Technical University of Denmark, Kongens Lyngby, Denmark
3. Pawel Wargocki — ORCID 0000-0003-3865-3560 — Department of Environmental and Resource Engineering, Technical University of Denmark, Kongens Lyngby, Denmark
4. Anna Laura Pisello — ORCID 0000-0002-4527-6444 — Environmental Applied Physics Lab at CIRIAF, Department of Engineering, University of Perugia, Perugia, Italy

## ▸ Abstract

This protocol describes a within-participant laboratory procedure for recording cognitive performance, physiological signals and perceived indoor environmental quality (IEQ) while participants work at a computer under two colour temperatures of white LED lighting and two urban soundscapes. It is the procedure with which the SYNAPSE dataset was collected at the Technical University of Denmark on 24–26 June 2025 (dataset: https://doi.org/10.5281/zenodo.23458777).

Each participant completes two sessions on the same day, one under a warm (2014 K setpoint) and one under a cool (6250 K setpoint) luminaire preset, separated by a 10–15 min break. A session (median 40 min; range 34–55 min in 2025) consists of a pre-session questionnaire (T0), a 5-min eyes-open baseline, an IEQ questionnaire (T1), a first round of four computerised tasks (n-back, Stroop, visual counting, flanker) with one soundscape over headphones, a task-experience, affect and IEQ questionnaire (T2), a second round of task variants (n-back, Stroop, shape comparison, flanker) with the other soundscape, and the same questionnaire again (T3). Four-channel EEG (Interaxon Muse S), wrist photoplethysmography, acceleration and skin temperature (ActiGraph LEAP), thermal video of the participants' faces (FLIR AX8) and room conditions (ATMOCUBE) are recorded throughout. Two participants can be tested at the same time.

The protocol covers recruitment, room and device preparation, the participant flow, data export, quality control and curation into a dataset organised according to the Brain Imaging Data Structure (BIDS). Two IEQ domains are controlled factors (visual: correlated colour temperature; acoustic: soundscape) while the thermal and air-quality domains are monitored, so that combined (multi-domain) effects on cognition, physiology and perception can be examined. Because all occupant and room data are aligned on a common session timeline, the data also support data-driven comfort and performance models and occupant-centric building operation. Where the 2025 data collection departed from good practice, the protocol states what was done and what to do in a replication.

## ▸ Image (optional)

Upload the SYNAPSE study logo: `docs/images/SYNAPSE_logo.png` (1200 × 1200 px; vector source `SYNAPSE_logo.svg`).

Image attribution: SYNAPSE study logo by Puneet Tomar, 2026. Licensed under CC BY 4.0.

## ▸ Keywords

indoor environmental quality, multi-domain IEQ, correlated colour temperature, lighting, soundscape, noise, cognitive performance, n-back, Stroop, flanker, EEG, photoplethysmography, skin temperature, infrared thermography, BIDS, building informatics

## ▸ External link

https://github.com/tomarp/synapse-project

## ▸ Manuscript citation

Leave empty until the Data Descriptor is published, then add its citation.

## ▸ Protocol status

We use this protocol and it's working.

---

# 2 · Guidelines & Warnings tab

## ▸ Guidelines

**Design.** 2 (lighting: warm, cool; between sessions) × 2 (soundscape: cafeteria babble, road traffic; between rounds) within-participant design. Counterbalance the lighting order across groups and reverse the soundscape order between a participant's two sessions. Prepare the full allocation (participant code, group, seat, lighting order, soundscape order per session) before the first test day.

**Task order.** Round 1: n-back with letters (levels 1→3), word Stroop, visual counting, arrow flanker. Round 2: n-back with digits, emoji Stroop, shape comparison, digit flanker. Task variant is therefore confounded with round; keep this order fixed so that sessions are comparable.

**Timing.** Test all participants at a similar time of day. Record the clock time of every phase in the operator log (Step 48).

**Concurrent testing.** Each participant needs their own laptop, EEG headset, wrist device and headphones. Keep each headset and laptop at a fixed seat for the whole day, and record the seat of every participant (as seen by the thermal camera).

**What the task platform does and does not do.** The browser platform presents the questionnaires and tasks and records the responses. It does not play the soundscapes, control the luminaires or the sensors, or synchronise the devices.

**Pseudonymisation.** Use pseudonymous codes (P01, P02, …) on every device, file and form. Keep the key linking codes to identities separately from the data.

**Expected data.** Per participant and session: about 400 trial-level responses across eight tasks, 40–55 min of four-channel EEG, continuous wrist PPG, acceleration and skin temperature, thermal snapshots of the face every 10 s, four questionnaires (T0–T3) and 1-min room records. In 2025 the 20 sessions produced 8,172 trial-level responses, 15.6 h of EEG, wrist data for 18 sessions (the data of one participant's device were not retrieved) and facial-temperature series for all 20 sessions.

## ▸ Before start

- Charge the EEG headsets and the wrist devices (at least 2 h).
- Synchronise the clocks of all computers (task laptops, EEG laptops, ActiLife PC, camera PC) with a network time server on each test day and note any remaining offset. **Note (2025):** the clocks were not synchronised; post-hoc checks showed the task laptops within about 1 s of the form server and the other devices within about 1 min.
- Check that the room monitor is logging.
- Run the task platform once from login to the end page on each laptop and check that a test response is recorded; then delete or label the test responses.
- Fix the task configuration for the whole study (trials per n-back level, flanker trials, page timers) and archive the deployed platform code with a version tag. **Note (2025):** the deployed code was not archived and the configuration changed during data collection (n-back 30, 60 or 20 trials per level; flanker 15, 60 or 20 trials per variant); the configuration of every session was reconstructed from the data.

## ▸ Safety warnings

- The EEG headbands and wrist devices are battery powered; do not use them while they are charging.
- Keep the soundscape playback level comfortable (**Recommendation:** below 70 dB(A) at the ear, checked with a sound level meter) and check comfort with the participant before round 1.
- Stop the session if a participant reports discomfort, dizziness or headache, and record the time and the reason in the operator log.

## ▸ Ethics statement

The study followed the procedure of the field-laboratory studies at the Technical University of Denmark (DTU) reported by Dave et al. (Build. Environ. 304 (2026) 115068). Each participant provided signed consent to participate and received a copy; the consent covered the EEG, wrist-device and thermal-camera recordings and the sharing of pseudonymised data. All participant-level personal information, in this case name and e-mail address, was pseudonymised in accordance with the General Data Protection Regulation (GDPR) at DTU; no Ethics Review Board approval was required to conduct this study. The thermal video shows faces and must be stored as restricted data. Users of this protocol must follow the regulations that apply at their institution.

## ▸ Sensitive content / confidentiality checkboxes

Leave both unticked.

---

# 3 · Materials tab

## ▸ Materials text

**Room and environment**

- Office-like test room with balanced mechanical ventilation and a window that can be shaded (2025: field laboratory of the Technical University of Denmark, 5.9 m × 2.9 m × 3.2 m, 1.6 m × 0.8 m window on the north-western façade, partially closed; Dave et al. 2026).
- Tunable-white LED ceiling luminaires with two stored presets (2025: warm 2014 K and cool 6250 K setpoints).
- ATMOCUBE multi-sensor room monitor (Atmotube): air temperature, relative and absolute humidity, air pressure, CO₂, PM₁, PM₂.₅, PM₄, PM₁₀, total VOC, VOC and NOx indices, illuminance and background sound level; 1-min records (2025: at the room centre between the two workstations).
- **Recommendation:** a calibrated illuminance meter or spectroradiometer for eye-level illuminance, CCT and melanopic EDI (CIE S 026), and a sound level meter with an ear simulator for the playback level. Neither was used in 2025.

**Per workstation**

- Laptop with a current Chromium-based browser and a mouse; desk and office chair.
- Over-ear headphones with active noise cancellation (2025: JBL Tune 770NC, ANC on) and a separate audio player for the soundscapes.
- Interaxon Muse S EEG headband (TP9, AF7, AF8, TP10; reference Fpz; 256 Hz), paired by Bluetooth with an acquisition laptop running BrainFlow (Python).
- ActiGraph LEAP v2 wrist device (green and ambient PPG at 25 Hz, three-axis acceleration at 32 Hz, skin temperature every 12 s) and a PC with ActiLife 7.1.

**Shared**

- FLIR AX8 thermal camera on a fixed mount facing both workstations at about 1.5 m (factory settings: emissivity 0.95, reflected temperature 20 °C), connected to a PC that stores the video stream and a snapshot about every 10 s.
- Soundscape recordings: binaural cafeteria babble (580 s, 44.1 kHz) and road traffic (803 s, 48 kHz); at equal playback gain the traffic recording is 4.2 dB(A) louder than the babble recording. **Note (2025):** the recordings were taken from online videos without recording their source and licence and cannot be redistributed; the dataset characterises both (`stimuli/soundscapes.json`: checksum, duration, level distribution, 1/3-octave spectra), and the SYNAPSE experiment platform provides spectrum-matched noise substitutes. **Recommendation:** use recordings with a documented source and an open licence.
- Task platform. 2025: version 1 of the SYNAPSE task platform (static web pages; questionnaires as embedded Google Forms). **Recommendation:** the SYNAPSE experiment platform, version 2.2.0 (https://doi.org/10.5281/zenodo.23768060; https://synapse.ptomar.com), whose built-in protocol "SYNAPSE full session" re-implements the tasks, stimuli, timings and questionnaires of the study and exports one ZIP per session (trials, questionnaire answers and event log as CSV, and the protocol with its random seed as JSON).
- Allocation sheet and operator log (paper or electronic).
- Recruitment flyer with a QR code linking to the sign-up form.

---

# 4 · Steps tab

## Section A – Recruitment and allocation (before the test days)

1. Recruit participants with a flyer shared on social media and posted on notice boards. A QR code on the flyer links to the sign-up form.
2. Include young, healthy adults without health conditions relevant to the experimental conditions (lighting, sound and indoor climate). **Recommendation:** state the eligibility criteria explicitly on the sign-up form.
3. Assign each participant a pseudonymous code (P01, P02, …), a group, a seat and the lighting and soundscape order from the allocation sheet, and schedule both sessions of a participant on the same day. **Note (2025):** ten participants took part; eight were tested in pairs at two workstations and two alone; six had the cool condition first and four the warm condition first.

## Section B – Room preparation (about 20 min before the participants arrive)

4. Set the luminaires to the preset of the first session (warm or cool according to the allocation) and close the shading. Write the preset and its CCT in the operator log. **Note (2025):** daylight entered the room during some sessions (operator log: "sunny; daylight entering room"), and illuminance and spectrum at the eye were not measured. **Recommendation:** measure eye-level illuminance, CCT and melanopic EDI at each workstation in every session.
5. Check that the room monitor records (live values update) and note the air temperature, relative humidity and CO₂.
6. Start the thermal camera recording; check that both seats are in the field of view and that a snapshot is written about every 10 s.
7. On each participant laptop, open the platform start page, set the colour theme to match the lighting (cool: dark theme; warm: light theme) and leave the screen at the login page.
8. Program each LEAP wrist device in ActiLife (start a few minutes before the participants arrive, stop after the end of the second session, correct date and time zone) and record which device goes to which participant.
9. Place the headphones and the soundscape player at each workstation and load the soundscape of round 1.

## Section C – Arrival and consent (about 10 min)

10. Welcome the participants, seat them according to the allocation and record the seat of each participant.
11. Explain the purpose and the procedure, answer questions, obtain signed informed consent (covering the recordings and the sharing of pseudonymised data) and give the participant a copy (first session only).
12. Ask the participant to complete the background questionnaire (first session only) with their participant code. **Note (2025):** the background questionnaire did not ask for the participant code, so the answers could not be linked to participants and are shared only in generalised, unlinked form.

## Section D – Sensor fitting and recording start (about 8 min)

13. Fit the LEAP device on the participant's non-dominant wrist, snug but comfortable.
14. Fit the Muse S headband with the electrodes on the forehead (AF7, AF8) and behind the ears (TP9, TP10). If a channel is noisy, adjust the fit.
15. Pair the headband with the acquisition laptop of that seat.
16. Enter the participant code and session letter in the acquisition script (for example P05A), start the EEG recording and check that all four channels show a stable signal. **Recommendation:** use an acquisition script that asks for the participant code at start, writes each sample exactly once and creates a new file for every run. **Note (2025):** the script appended its display buffer to the output file about every 100 ms (each sample stored about 18 times), restarts appended to the same file and the participant code was edited in the script by hand; the recordings were de-duplicated losslessly and assigned to participants from file identifiers, recording times, logged restarts and the fixed seat–headset mapping.
17. Log the EEG start time and any problem.

## Section E – Pre-session questionnaire and baseline (about 10 min)

18. The participant logs in on the platform with their participant code and session letter (A: first session of the day; B: second session) and presses START.
19. The participant completes questionnaire T0: health screening (hearing, vision, neurological conditions, medication), mental, physical and emotional energy, clothing, caffeine and meal, cold symptoms, sleep and a first rating of the room.
20. Baseline: the participant sits still with eyes open for 5 min while the platform shows the baseline page. Do not talk to the participant during the baseline.
21. The participant completes questionnaire T1: sensation, satisfaction and preference for the thermal, air-quality, visual and acoustic environment (five-point scales; preferences with three options).

## Section F – Round 1 (median 15.8 min in 2025)

22. Start soundscape 1 on the player, ask the participant to put on the headphones (ANC on) and check that the level is comfortable.
23. n-back with letters: levels 1, 2 and 3 in sequence, target ratio 0.3; the participant responds TARGET when the letter equals the one n positions back. Each task page shows a 5-min timer, after which a Continue button appears; a task ends when its trials are completed or the participant continues.
24. Word Stroop: the participant names the ink colour (red, green, blue or yellow) of a colour word; all trials are incongruent.
25. Visual counting: the participant types the number of objects in an image.
26. Arrow flanker: the participant indicates the direction of the central arrow (left or right) among congruent, incongruent and neutral flankers.
27. Log any interruption, restart of a task page or EEG problem with its time.

## Section G – Questionnaire T2 and soundscape change (about 2–4 min)

28. The participant completes questionnaire T2: task difficulty, focus, relaxation/alertness, emotional stability, engagement, cognitive load, emotional valence and arousal (nine-point scales; focus seven-point), followed by the T1 items.
29. Change the soundscape on the player to soundscape 2 and log the time of the change. **Note (2025):** the change took place between the end of round 1 and the start of round 2 (median window 2.4 min) but was not time-stamped, so the sound during T2 is not known.

## Section H – Round 2 (median 12.6 min in 2025)

30. n-back with digits: levels 1, 2 and 3 in sequence.
31. Emoji Stroop: the participant names the ink colour of a word shown with an emoji. **Recommendation:** record the emoji of every trial (not recorded in 2025).
32. Shape comparison: the participant decides whether the two shapes in an image are the same or different.
33. Digit flanker: the participant indicates the parity (odd or even) of the central digit.
34. Log any interruption with its time.

## Section I – Questionnaire T3 and end of the session (about 3 min)

35. The participant completes questionnaire T3 (same items as T2).
36. Stop the soundscape; the participant takes off the headphones.
37. Stop the EEG recording after T3 has been submitted and note the time. Keep the headband on if the second session follows directly.
38. Record the session end time in the operator log.

## Section J – Break and second session (10–15 min break)

39. During the break, switch the luminaires to the other preset and change the platform theme accordingly; log the preset and the time. Record whether the participant stays in the room or leaves it.
40. Run the second session with session letter B and the reversed soundscape order: repeat Step 16 (restart the EEG acquisition with the new session letter) and Sections E to I.
41. At the end of the second session, remove the sensors and give the participant the compensation (2025: vouchers or gift cards).

## Section K – Data export and quality control (same day)

42. Stop the thermal recording and copy the video and snapshot folders, named by date and participant codes.
43. Download the LEAP devices in ActiLife (raw files and CSV exports of acceleration, PPG, skin temperature, inter-beat intervals, heart rate and heart-rate variability), one folder per participant.
44. Copy the EEG files of each acquisition laptop into a separate folder per laptop; do not merge folders from different laptops.
45. Export the room-monitor data of the test days, keeping the Unix timestamp column.
46. Export the task responses, the platform event log and the questionnaires T0–T3.
47. Export the deployed questionnaire definitions (all items and answer options) together with the responses.
48. Complete the operator log: date, group, participants and seats, lighting preset and CCT, platform theme, soundscape order, session start and end times, soundscape change times, interruptions, device restarts and any deviation.
49. Check on the same day that every participant and session has one EEG recording of plausible duration, one wrist recording, thermal snapshots about every 10 s without long gaps, all eight task variants and four questionnaires (T0–T3). **Expected result:** complete data for every participant and session. **Note (2025):** two sessions lost the last ~8 min of EEG after Bluetooth dropouts that were not noticed, and a camera failure removed the baseline of one session.

## Section L – Curation into BIDS

50. Keep the raw data as a read-only archive and inventory every raw file with its SHA-256 checksum.
51. Curate the archive with the SYNAPSE curation code (https://github.com/tomarp/synapse-project): trial tables with stimulus-based re-scoring, EEG de-duplication and export to BrainVision, wrist signals as BIDS physiological recordings, questionnaire coding from the deployed form definitions (clothing insulation estimated following ASHRAE 55-2020), timing-based linkage of questionnaires without participant code, facial temperatures reconstructed from the thermal snapshots, room data, a common session timeline and quality-control tables.
52. Record every value that is not read from a raw file (operator statements, corrections, device settings) in the decision register, with its basis.
53. Run the curation tests and the BIDS validator, and publish the dataset with its data dictionary, decision register and raw-file inventory. **Expected result:** a BIDS dataset that passes the validator without errors (2025: https://doi.org/10.5281/zenodo.23458777).

---

# 5 · References tab

1. Dave, T., Andersen, R. K. & Wargocki, P. Sensory influence and overall comfort: combined effects of thermal, acoustic, and visual stimulus intensity in office environments. Build. Environ. 304, 115068 (2026). https://doi.org/10.1016/j.buildenv.2026.115068
2. Torresin, S., Pernigotto, G., Cappelletti, F. & Gasparella, A. Combined effects of environmental factors on human perception and objective performance: a review of experimental laboratory works. Indoor Air 28, 525–538 (2018). https://doi.org/10.1111/ina.12457
3. Schweiker, M. et al. Review of multi-domain approaches to indoor environmental perception and behaviour. Build. Environ. 176, 106804 (2020). https://doi.org/10.1016/j.buildenv.2020.106804
4. O'Brien, W. et al. Introducing IEA EBC annex 79: key challenges and opportunities in the field of occupant-centric building design and operation. Build. Environ. 178, 106738 (2020). https://doi.org/10.1016/j.buildenv.2020.106738
5. Eriksen, B. A. & Eriksen, C. W. Effects of noise letters upon the identification of a target letter in a nonsearch task. Percept. Psychophys. 16, 143–149 (1974). https://doi.org/10.3758/BF03203267
6. Gorgolewski, K. J. et al. The brain imaging data structure, a format for organizing and describing outputs of neuroimaging experiments. Sci. Data 3, 160044 (2016). https://doi.org/10.1038/sdata.2016.44
7. Pernet, C. R. et al. EEG-BIDS, an extension to the brain imaging data structure for electroencephalography. Sci. Data 6, 103 (2019). https://doi.org/10.1038/s41597-019-0104-8
8. CIE S 026/E:2018. CIE system for metrology of optical radiation for ipRGC-influenced responses to light. International Commission on Illumination (2018). https://doi.org/10.25039/S026.2018
9. ANSI/ASHRAE Standard 55-2020. Thermal environmental conditions for human occupancy. ASHRAE (2020).
10. Tomar, P., Dave, T., Wargocki, P. & Pisello, A. L. SYNAPSE: cognitive performance, EEG, wrist physiology, facial thermography and indoor environment under warm and cool LED lighting and urban soundscapes. Zenodo (2026). https://doi.org/10.5281/zenodo.23458777
11. Tomar, P. SYNAPSE experiment platform: cognitive experiments in the browser (Version 2.2.0). Zenodo (2026). https://doi.org/10.5281/zenodo.23768060

---

# 6 · Acknowledgements tab

## ▸ Acknowledgements

We thank the participants. The experiments were conducted in the field laboratories of the Department of Environmental and Resource Engineering, Technical University of Denmark.

## ▸ Funding

- Funder: European Union, Horizon Europe research and innovation programme, Marie Skłodowska-Curie Doctoral Network MuSIC
- Grant ID: 101073357

---

# 7 · Troubleshooting tab

## ▸ Troubleshooting

- **EEG dropouts.** Bluetooth dropouts were usually preceded by a frozen display. Watch the live signal, restart the acquisition immediately and log the time. In 2025 two sessions lost the last ~8 min of EEG unnoticed.
- **Stale identifiers.** Make the participant code a prompt or a command-line argument of the acquisition script, never a value edited in the script.
- **Headphones over the temporal electrodes.** Over-ear headphones press on TP9 and TP10; in 2025 these channels were largely contaminated, whereas AF7 and AF8 were mostly usable. Use in-ear earphones when the temporal channels matter.
- **Thermal camera.** Record radiometric data if absolute skin temperatures are needed; a rendered video supports only relative temperatures.
- **Questionnaires without participant code.** Embed the participant code and session in every form (for example as pre-filled URL parameters) so that the forms need not be linked to participants by their submission times.
- **Stimulus answer keys.** Check the answer key of every task image with two independent raters before the study. In 2025 all 13 counting images were rated ambiguous (9) or ill-defined (4), and two shape-comparison images were identical files with opposite keys.
- **Configuration drift.** Keep one archived platform version for the whole study and log any deliberate change.
- **Soundscape timing and level.** Play the soundscapes from a player that logs start and stop times, and calibrate the level at the ear before the study.
