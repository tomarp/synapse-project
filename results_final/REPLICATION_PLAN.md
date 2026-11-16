# Pre-specified replication plan: wrist physiology and thermal preference within persons

Written 2026-11-16, **before any outcome data of the replication dataset were opened**. At the time of writing, only the
dataset's documentation (README, the methods and appendix of the source paper, its code) and the column names of
`df_cozie_env.csv` had been read. The analysis code is developed on data in which the outcome (`thermal`) is permuted within
participants ("blind mode"); it is frozen in a commit and then run once on the true outcome. Deviations are listed in the
paper.

## 1. Background: what the SYNAPSE laboratory study showed

SYNAPSE (10 adults, two sessions each, 26 degC office; registered blind analysis, plan `7b7c552`, pipeline `2174976`):

- Registered (confirmatory): starting cognitive work raised wrist skin temperature (+0.25 degC) and heart rate (+2.4 bpm);
  heart rate was 3.3 bpm lower in the second session (session order); light colour and soundscape type had no credible
  effect on wrist temperature, heart rate or thermal votes; thermal satisfaction fell when work and sound started.
- Exploratory (discovery): within participants, the session with the larger wrist warming was the session with the larger
  loss of thermal satisfaction (r = -0.84, n = 9); between participants the association was weaker (r = -0.39); for acoustic
  satisfaction the association was between participants only.

These exploratory findings are hypotheses. This plan tests them, and field analogues of the registered effects, in an
independent dataset.

## 2. Replication dataset

Tartarini, Schiavon, Quintana & Miller (2022), *Personal comfort models based on a 6-month experiment using environmental
parameters and data from wearables*, Indoor Air: 20 adults in Singapore, about 180 days, right-here-right-now surveys on a
smartwatch (thermal preference: warmer / no change / cooler), wrist skin temperature (iButton on the inner side of the
wristband), near-body temperature, heart rate (Fitbit), air temperature and humidity near the participant, self-reported
clothing, activity and air movement. Public at github.com/FedericoTartarini/dorn-longitudinal-tc-study
(`data/df_cozie_env.csv`; only this text file is read, no pickles). Its sha256 is recorded at download.

## 3. Data preparation (fixed in advance; the source paper's published exclusions)

Keep a survey if: indoors (`indoorOutdoor == 11`); not in a transitory situation (`change == 10`); not exercising
(`met != 11`); response time >= 3.2 s; `t-nb < t-skin + 1`; `t-skin`, `t-env`, `rh-env`, `thermal` not missing;
`t-skin` between 25 and 38 degC. Outcome: thermal preference as an ordered variable y = -1 (warmer), 0 (no change),
+1 (cooler), so that higher y means more warm discomfort. A participant enters an analysis if they have at least 100 retained
surveys and at least 10 surveys in each of at least two outcome categories. If a participant uses only two categories, the
ordinal model reduces to a binary logit for that participant.

## 4. Hypotheses, tests and decision rules

All tests two-sided at 0.05 unless a direction is stated. Participant is the unit of inference throughout.

**H1 (primary; replication of the discovery).** Within a participant, a higher wrist skin temperature goes with a greater
preference for cooler.
- Test: for each participant, a proportional-odds model of y on `t-skin` (degC). The participant slopes (log-odds per degC)
  are pooled by random-effects meta-analysis (restricted maximum likelihood, Hartung-Knapp interval).
- Replication is declared if the pooled slope is positive with a 95 % interval excluding zero **and** the slope is positive
  in a number of participants significant by a two-sided binomial sign test (15 or more of 20).
- Effect size reported as the pooled odds ratio per degC and as the average change in the probability of preferring cooler
  per degC; heterogeneity as tau and the 95 % prediction interval.

**Secondary hypotheses (Holm-adjusted together, five tests):**

- **H1b (skin temperature adds to the environment).** The pooled slope of `t-skin` remains positive when each participant's
  model also contains air temperature, relative humidity, clothing, activity, perceived air movement and hour of day
  (sine and cosine).
- **H2 (within differs from between).** In a linear mixed model of y on the within-person deviation of `t-skin` and the
  person mean of `t-skin` (random intercepts and random within-person slopes), the contextual effect (between minus within
  slope) is tested by a participant bootstrap (2000 resamples). SYNAPSE suggests a weaker between-person association; the test
  is two-sided.
- **H3 (out-of-sample value).** For each participant, 5-fold cross-validation blocked in time compares the log-loss of an
  ordinal model with the environmental and self-report predictors of H1b against the same model plus `t-skin`. Prediction:
  adding `t-skin` lowers the log-loss in a majority of participants (binomial sign test) and on average (exact sign-flip test
  on the participant differences).
- **H4 (session order / first exposure; field analogue of the registered order effect).** Within a participant, heart rate
  at the surveys of the first 7 days of participation is higher than at the surveys of days 8-28, adjusting for activity,
  hour of day (sine, cosine) and air temperature. Test: per-participant linear model, coefficient of the first-week
  indicator, pooled as in H1. Direction predicted: higher in the first week.
- **H5 (non-thermal environment; field analogue of the registered light and sound results).** Within a participant, with
  the thermal predictors of H1b in the model, neither sound level (`Noise`, per 10 dB) nor illuminance (`Light`, per
  doubling) changes thermal preference: the pooled log-odds are tested for equivalence to zero within +-0.18 (odds ratio
  0.83 to 1.20) by two one-sided tests; H5 counts as one test (both must be equivalent). It is run only if at least 10
  participants have at least 100 surveys with the respective sensor value.

**Descriptive, not tested:** the within-person association of heart rate with y; wrist temperature and heart rate by
self-reported activity (field analogue of the registered work effect); participant-level heterogeneity of the H1 slope against
participant characteristics.

## 5. Sensitivity analyses (reported whatever their result)

(a) binary outcome cooler vs not; (b) the gradient `t-skin - t-nb` in place of `t-skin`; (c) without the source paper's
exclusions except indoors; (d) surveys at home vs at work; (e) leave-one-participant-out pooled slope; (f) H4 with the first
14 days against days 15-42, and with Fitbit resting heart rate per day.

## 6. Interpretation rules

- H1 replicated: the within-person link of wrist warming and warm discomfort is supported in the laboratory and in the field.
- H1 not replicated: the SYNAPSE discovery is reported as not generalising beyond its protocol, and the paper's conclusion
  changes accordingly.
- Secondary hypotheses are interpreted only with their Holm-adjusted p-values. A non-significant H4 is reported as
  non-replication of the order effect outside the laboratory.
- No hypothesis, exclusion or model is changed after unblinding; anything added later is labelled exploratory.
