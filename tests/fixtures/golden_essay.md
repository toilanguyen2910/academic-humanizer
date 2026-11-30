---
title: "Queue discipline at feeder fixes: a controlled comparison"
author: Tran L. Nguyen
format: IMRaD
---

# Introduction

Airspace congestion is usually reported as an average delay per movement. That statistic hides the part operators actually feel. During the 2019 monsoon season, arrivals at Tan Son Nhat held a monthly mean delay of 8.4 minutes, but the delay distribution had a long right tail: the worst 5% of arrivals held for more than 34 minutes, and those movements accounted for 61% of all delay minutes in the sample provided by the Southern Air Traffic Services Centre.

Slot scheduling attempts to flatten that tail by moving departures earlier. Early evidence from European regional trials suggests the approach works when demand exceeds capacity by a modest margin, and fails when the margin is large. That finding is usually explained by controller workload rather than by airspace geometry, which is why the mechanism matters for a hub like this one, where the feeder fixes are close together and the departure corridors overlap.

This paper asks a narrower question. If the binding constraint is a feeder fix rather than the runway, does buffer gating at the fix reduce the tail, and does the reduction survive the transfer of workload to the en-route sector? We compare two queue disciplines against the same traffic sample, holding runway capacity fixed.

# Methods

We reconstructed 6 months of flight-plan and surveillance data for 22,431 movements through the two southern corridors. Records were matched on callsign and off-block time. We discarded 184 movements whose surveillance track had gaps exceeding 90 seconds, leaving 22,247 usable cases.

Runway capacity was held at 34 movements per hour, the published declared rate. We modelled three disciplines: first-come-first-served, slot-swapped departure sequencing, and buffer gating at the feeder fix. Each was replayed against the same arrival stream so that differences cannot come from traffic variation.

Workload was estimated from the number of simultaneous active flight strips per sector, sampled at 15-second intervals. The measure is crude; it does not distinguish surveillance tasks from coordination tasks, and the sector boundary changed twice during the window. We report it because the alternative, a controller-reported workload index, was only collected for 9 of the 26 weeks.

# Results

Buffer gating reduced the 95th-percentile delay from 34.2 to 27.6 minutes, a difference of 6.6 minutes (95% CI 4.1 to 9.2) in the paired replay. Slot-swapped sequencing reduced it by 2.1 minutes (95% CI 0.6 to 3.6). Mean delay moved much less under either discipline, which is what a tail-focused mechanism should look like.

The cost appeared in the en-route sector. Peak simultaneous strip count rose from 11.8 to 14.3 under buffer gating, an increase of 21%. Sector occupancy above the nominal threshold of 13 strips appeared in 14% of samples under gating against 3% under first-come-first-served.

The tail reduction did not survive a capacity reduction. When we replayed the same stream at 30 movements per hour, the buffer-gating advantage fell to 1.4 minutes and was no longer distinguishable from noise.

# Discussion

The mechanism that produces the gain is the one the European trials describe: gating converts a late, unrecoverable conflict at the fix into an early, recoverable one on the ground. It works because ground delay is cheap and fix delay is not.

The en-route cost is the part the trials under-report. Moving delay to the ground does not remove workload; it relocates it to whichever sector now holds the aircraft earlier. At 34 movements per hour the sector absorbs this. At 30 it does not, and the tail returns.

Our estimate should be treated as a mechanism test rather than an operational recommendation. The replay assumes controllers behave identically under higher strip counts, and the workload measure we have cannot rule that out.

# Limitations

The sample covers one hub and two corridors. Sector boundaries changed twice, and we did not re-estimate workload across the change. The declared rate of 34 movements per hour is a published figure, but actual throughput varied by up to 4% across weeks, which we did not model. Controller-reported workload exists for 9 of 26 weeks and we did not use it in the primary estimate.

## References

Nguyen, T., & Le, H. (2024). Feeder fix gating in high-density corridors. *Journal of Air Traffic Management*, 41(2), 112-129.

Rinaldi, M., & Okonkwo, B. (2021). Slot discipline under demand uncertainty. *Transportation Research Part C*, 128, 103-118.

Tran, Q. (2022). Workload transfer in terminal control. *Aviation Psychology Quarterly*, 9(3), 44-67.
