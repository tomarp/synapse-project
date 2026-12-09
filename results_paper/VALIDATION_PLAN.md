# Pre-specified validation plan: does wrist skin temperature tell more than the air around the wearer?

Written 2026-11-17, **before any data row of the two validation datasets was opened**. At the time of writing, only the
datasets' documentation (Zenodo/Dryad records, the variable descriptions, the repository README, the methods of the source
papers) and the column names of the two CSV files had been read; their SHA-256 are recorded below. The SHA-256 of this file
is timestamped with OpenTimestamps before the data are opened. The analysis code is developed on data in which the outcome is
permuted within participants ("blind mode"), frozen, and then run once on the true outcome. Deviations will be listed in the
paper; anything added later is labelled exploratory.

## 1. Background: what is known and what motivates the hypotheses

- SYNAPSE laboratory (registered): at a constant 26 degC, starting cognitive work raised wrist skin temperature; exploratory:
  the session with more wrist warming was the one with the larger loss of thermal satisfaction (9 occupants).
- Field test 1 (pre-specified, Tartarini et al. 2022, Singapore, 19 participants, 9564 surveys): within a person a warmer
  wrist went with a greater preference for cooler in 19/19 participants (pooled 0.51 log-odds per degC). Exploratory
  analyses after unblinding: with the wristband's near-body temperature in the model the skin slope fell to 0.13; split into
  the part predicted within person by near-body and air temperature (ambient component) and the remainder (skin-specific
  component), the ambient component carried 0.75 and the skin-specific component 0.13 log-odds per within-person SD; out of
  sample, skin temperature added nothing to near-body temperature (mean change in log-loss -0.0006 nats per vote, 8/19
  participants better), and near-body temperature instead of skin temperature performed the same.
- Literature: personal comfort models use skin temperature as an input (Liu et al. 2019; Tartarini et al. 2022), and some
  studies found environmental sensors as or more informative than wrist skin temperature (Aryal & Becerik-Gerber 2019), but
  no study has tested within persons whether skin temperature carries information beyond the air temperature measured at
  the person. Liu et al. (2019) report that ankle skin temperature was more predictive than wrist skin temperature.

The hypotheses below turn the exploratory findings of field test 1 into predictions for two independent datasets, one in a
temperate climate including winter (where preferring warmer is common) and one with a fixed room sensor in addition to the
wearable sensors.

## 2. Datasets

**B (Berkeley).** Liu, Schiavon, Das, Jin & Spanos (2019), Building and Environment 162:106281; data doi 10.15146/R3S68S
(Zenodo record 4599655, CC0), file `raw_data_Liu.csv`, sha256
`5cf458abe9bcf3dc607f8807f8e2502bcdde69c78a4affa9fbbca238233471c2`. 14 adults, Berkeley and San Francisco Bay Area,
December 2016 to June 2017, 2-4 weeks each, daily life; phone surveys (location indoor 1 / outdoor -1; thermal sensation
continuous -3 to +3; thermal preference warmer = 1, no change = 0, cooler = -1). iButton DS1923 every minute on the wrist
skin, the ankle skin, and facing outward on a badge on the lower trouser leg (near-body air temperature, "PantT");
Polar H7 heart rate; phone accelerometer in a wrist pocket; outdoor weather. The file gives, per vote, the mean, gradient
and SD of each signal over 5, 15 and 60 min before the vote.

**E (ENTH).** Quintana, Abdelrahman, Frei, Tartarini & Miller (2021), BuildSys DATA'21, doi 10.1145/3485730.3493693; data
doi 10.5281/zenodo.5502441 (CC BY 4.0), file `enth_tabular_merged.csv`, sha256
`fe6d5b6978fd273007964fa865e2af8dd79e3bafdecefcb00286f9650e83c50a`. 17 students (21-27 years), university campus in
Singapore, 4 weeks in 2021; Cozie smartwatch surveys with the same questions as field test 1 (`thermal` 9 warmer, 10 no
change, 11 cooler); iButtons on the Fitbit wristband for wrist skin (`skin_temp`) and near-body (`nb_temp`) temperature;
heart rate; fixed room sensors of the zone the participant is in (`temp_zone`, `humidity_zone`).

Only these CSV files are read (no pickles, no other files).

## 3. Data preparation (fixed in advance)

Outcome y = -1 (prefer warmer), 0 (no change), +1 (prefer cooler); B: y = -`therm_pref`; E: y = `thermal` - 10.

**B:** keep votes with `location` = 1 (indoor), y present, `mean.WristT_5` between 25 and 38 degC and `mean.PantT_5`
between 10 and 40 degC. Signals: wrist skin = `mean.WristT_5`, near-body = `mean.PantT_5`, ankle skin = `mean.AnkleT_5`
(each the mean over the 5 min before the vote, the window of the SYNAPSE laboratory analysis). Covariates: hour of day
(sine, cosine, local time from `Vote_time`), wrist activity log(1 + `mean.act_5`), outdoor air temperature
`mean.Temperature_60`. Rows with a missing covariate are dropped from models that use it.

**E:** keep surveys answered indoors (`indoor/outdoor` = 11), not in a transitory situation (`change` = 10), not exercising
(`met` != 11), with `response_speed` >= 3.2 s, `nb_temp` < `skin_temp` + 1, `skin_temp` between 25 and 38 degC, y present
(the exclusions of field test 1). Signals: wrist skin = `skin_temp`, near-body = `nb_temp`, room air = `temp_zone`.
Covariates: hour of day (sine, cosine, local time), clothing (ordinal 0-3), activity (sitting, standing indicators; resting
reference), perceived air movement (`air_vel` = 11), room relative humidity `humidity_zone`.

A participant enters if they have at least 20 retained votes and at least 5 votes in each of at least two outcome
categories.

## 4. Primary estimator

A Bayesian hierarchical cumulative-logit model of all retained votes of a dataset: person-specific ordered thresholds
(first threshold Normal(-2, 2), gap LogNormal(1, 0.75)); predictors centred on each person's mean (within-person
associations); a population slope per predictor with Normal(0, 1) prior and a person-specific deviation with SD
HalfNormal(0.5). PyMC with nutpie, 4 chains x 1000 draws after 1000 tuning steps, seed 20261105. Convergence: R-hat <= 1.01,
bulk ESS >= 400, no divergent transitions; otherwise tuning is lengthened (target acceptance 0.95) and the change reported.
(In field test 1 this estimator reproduced the two-stage meta-analysis: 0.50 vs 0.51.)

## 5. Hypotheses, tests and decision rules

Each hypothesis is tested separately in B and E. A hypothesis is called **supported** if it meets its rule in both datasets,
**partly supported** if in one, **not supported** if in neither. This conjunction rule is conservative, so no further
multiplicity adjustment is applied to the primary hypotheses.

- **P1 (generalisation).** Within a person, higher wrist skin temperature goes with a greater preference for cooler. Model:
  y on wrist skin temperature. Rule: population slope > 0 with the 95 % credible interval excluding 0.
- **P2 (mostly ambient).** The association of wrist skin temperature with preference is carried mainly by its ambient
  component. Within each person, wrist skin temperature is regressed on the air temperature(s) measured at the person
  (B: near-body; E: near-body and room air); the fitted values are the ambient component and the residuals the
  skin-specific component; both are scaled by their within-person SD and entered together, with the covariates of
  section 3. Rule: the population slope of the ambient component exceeds that of the skin-specific component (posterior of
  the difference > 0, 95 % credible interval excluding 0).
- **P3 (a near-body thermometer suffices out of sample).** A model with near-body temperature predicts preference as well as
  the same model with wrist skin temperature instead. Cross-validation: each participant's votes in time order are split
  into 5 contiguous blocks; fold f is the f-th block of every participant; a pooled proportional-odds model (person
  indicators for the location, common slopes; statsmodels OrderedModel) is trained on the other folds, with the covariates
  of section 3 plus either near-body or wrist skin temperature. Δ = mean test log-loss per vote with skin minus with
  near-body, per participant. Rule: equivalence, i.e. the 90 % interval of the mean Δ over participants (participant
  bootstrap, 4000 resamples) lies within ±0.01 nats per vote. The margin equals the whole average out-of-sample gain from
  adding a wearable temperature to the air temperature logged near the participant in field test 1 (0.010 nats), the
  smallest difference that would matter for the choice of sensor.

Secondary (reported with their own rules; not part of the conjunction):

- **S1 (cool side).** Within a person, higher wrist skin temperature goes with a lower probability of preferring warmer:
  hierarchical logit (same structure) of "prefer warmer" vs not on wrist skin temperature; rule: slope < 0, 95 % CrI
  excluding 0. Run in a dataset only if at least 10 participants have at least 5 "prefer warmer" votes.
- **S2 (skin added to near-body).** As P3, Δ = log-loss of the model with near-body and skin minus with near-body only;
  reported as an estimate with 90 % interval; prediction: within ±0.01.
- **S3 (ankle, B only).** P1 and P2 with ankle skin temperature in place of wrist skin temperature; two-sided, descriptive.
- **S4 (thermal sensation, B only).** Linear mixed model (person random intercepts and slopes) of thermal sensation on the
  person-centred wrist skin temperature, alone and with the near-body temperature; descriptive.

## 6. Sensitivity analyses (reported whatever their result)

(a) two-stage estimator for P1: per-participant proportional-odds model (binary logit if two categories), random-effects
meta-analysis (REML, Hartung-Knapp), participants with at least 50 votes and 10 in each of two categories; (b) B with the
15-min means; (c) including outdoor votes; (d) binary outcome prefer cooler vs not for P1; (e) P2 without covariates;
(f) effect priors twice as wide; (g) P3 with per-participant models as in H3 of field test 1, for participants with at least
50 votes.

## 7. Reporting

All three field datasets (field test 1, B, E) are shown side by side for P1, P2 and P3; the estimates of field test 1 are
labelled exploratory for P2 and P3 because they generated these hypotheses. A random-effects summary across the three
datasets is descriptive only. Results are reported whatever their direction; if P2 or P3 is not supported, the conclusion
that a wrist skin sensor acts mainly as a personal thermometer is withdrawn or qualified accordingly.
