# Latency variance in urban air mobility dispatch queues

Airspace congestion near regional hubs rarely breaks on average load. It breaks on bursts. During clear Tuesday mornings at Tan Son Nhat, flight-plan clearances settle within 1.8 seconds (Tran & Le, 2024, p. 112), yet a single convective cell over the southern corridor forces five departures into simultaneous holding patterns and triples controller coordination latency within four minutes.

Most discrete-event simulators miss that cliff because they sample inter-arrival gaps from stationary Poisson distributions. Real terminal airspace behaves differently. When crosswind gusts exceed 18 knots, sequencing rules widen longitudinal separation from 3.0 to 5.0 nautical miles, which starves the downstream arrival slot and creates backpressure across three adjacent feeder sectors before any radar screen flashes red. Fig. 2 plots those queue spikes across 412 peak-hour runs.

Can dynamic slot auctions absorb the shock? Early evidence from European regional trials points to a mixed verdict. In Hamburg's 2023 pilot, priority bidding cut median taxi delay by 14.8% for commuter turboprops (Muller et al., 2023, pp. 44-47), though small charter operators complained that reserve-price floors priced them out during late-afternoon banks. Cost shifted rather than disappeared.

Our own lab traces point to a simpler fix: buffer gates at feeder fixes rather than auctioning runway minutes. Holding aircraft two sectors upstream costs fuel, obviously, yet preserves first-come fairness while cutting ground-stop cascades by nearly a third across 90 simulated storm windows. Why did earlier studies miss that lever? Almost all of them fixed sector capacity as a static scalar instead of modeling runway-exit occupancy after wet-braking runs. Until dispatch tools treat weather-induced exit lag as a first-class state variable, smarter bidding algorithms will keep optimizing the wrong bottleneck.

Wait times tell only half the operational story, though. Controllers we interviewed at Tan Son Nhat pointed out a quieter friction: voice-channel saturation spikes long before radar spacing hits minimum limits, especially when regional turboprops request altitude step-downs inside convective deviations. No queue formula captures radio fatigue cleanly. Any real-world scheduler therefore needs conservative slack margins built around human workload peaks, even when runway geometry suggests spare capacity on paper.

## References

Muller, K., Becker, H., & Schultz, A. (2023). Slot allocation under convective disruption. Transport Research Part C, 148, 41-59.
Tran, M. H., & Le, Q. D. (2024). Terminal queue telemetry in Southeast Asian hubs. Aviation Systems Review, 9(2), 108-125.
