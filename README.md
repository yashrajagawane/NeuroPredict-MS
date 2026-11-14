# NeuroPredict-MS

### Researching future CIS-to-MS conversion with longitudinal data

**Deep Learning Approach for Prediction of Multiple Sclerosis Using Hybrid RNN & LSTM**

[![Project checks](https://github.com/yashrajagawane/NeuroPredict-MS/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/yashrajagawane/NeuroPredict-MS/actions/workflows/ci.yml)

NeuroPredict-MS is a final-year research and education project exploring whether genuine, patient-linked clinical histories can support future conversion prediction from Clinically Isolated Syndrome (CIS) to Multiple Sclerosis (MS).

> **Research prototype only.** This project is not a medical diagnostic or treatment system. No validated prediction model or patient-data workflow is currently available.


## Research objective

The intended research question is whether information available at a defined index time can help estimate a patient's later conversion from confirmed CIS to MS over a clinically justified future period.

This is a future-outcome task. It is not cross-sectional classification of people who already have MS versus healthy controls. The index date, prediction horizon, eligibility rules, diagnostic criteria, and outcome adjudication require suitable longitudinal evidence and clinical review before model development.

The proposed neural architecture is **SimpleRNN → LSTM → Dense output layer**. Its suitability will be evaluated only after a valid cohort, labels, and temporal input structure are established.
