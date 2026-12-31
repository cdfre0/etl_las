# Findings

Answers to the 12 questions in the brief. Each number comes from the table named under the heading, in schema
`marts`. Definitions are in section 5 of the specification.

**Applies throughout**
- "Attendance time" is the time until the first fire engine arrived. The source has no times above 1,200 seconds
  (20 minutes). Longer ones seem to be missing rather than cut to 1,200, so averages are slightly too low.
- 150,252 incidents (7.4 %) have no attendance time. They are left out of Q1, Q2 and Q9.
- The data runs from January 2009 to September 2026. Yearly comparisons stop at 2025, the last full year.

## Group A: response times

### Q1: How has attendance time changed per borough over 15 years?
*`rpt_q01_attendance_trend`, `rpt_q01_attendance_by_borough_year`*

**There is no steady 15-year trend across London, but nearly every borough has become slower since 2021.**
- London's mean went up and down: 317 s in 2011, a peak of 333 s in 2015, a low of 301 s in 2020, and 329 s in 2025.
- The rise of 2014-2015 came just after ten stations closed in January 2014. That is a coincidence in time, not proof
  of the cause.
- From 2021 to 2025 the trend is slower in 32 of 33 boroughs. Sutton is the exception.
- Over 2011-2025, 15 boroughs trend slower and 18 faster. The clearest slowdowns are Camden (+2.1 s per year)
  and Havering (+1.8 s per year). Sutton improved most, from 361 s to 321 s.
- In 2025 Kensington and Chelsea was fastest (277 s) and Hillingdon slowest (386 s).
- The slow cases got slower too. The 90th percentile, the time that one in ten incidents exceeds, was higher in 2025 than
  in 2021 in all 33 boroughs. In 2025 it ran from 411 s in the City of London to 576 s in Havering.

**Limitation:** a straight line describes these ups and downs poorly. It fits best in Sutton (R² 0.87), Barnet, Havering
and Camden (about 0.5 each). 2020 and 2021 were also unusual because of the pandemic.

### Q2: What share of incidents meets the 6-minute target, in Inner and Outer London?
*`rpt_q02_target_by_area`*

**Inner London meets it far more often: 77.8 % against 61.9 % over the whole period.**
- The best year was 2020: 82.7 % in Inner and 68.8 % in Outer London.
- By 2025 this had fallen to 73.7 % and 59.8 %.
- Inner London had dropped before, from 81.8 % in 2013 to 74.0 % in 2015.

**Limitation:** boroughs are grouped as in the London Borough Profiles, which put Greenwich in Outer London, and
Haringey and Newham in Inner London. Another official grouping differs.

### Q3: What causes delays, and how much travel time do they add?
*`rpt_q03_delay_reasons`, `rpt_q03_delay_reasons_by_engine`*

**Traffic is the most common recorded reason, and a wrong or incomplete address costs the most time.**

| Reason | Share of recorded delays | Extra travel time, 1st engine | 2nd engine |
|---|---:|---:|---:|
| Traffic, roadworks, etc. | 50.6 % | +18 s | +11 s |
| Traffic calming measures | 16.3 % | -2 s | -3 s |
| Address incomplete or wrong | 14.0 % | +95 s | +97 s |
| Arrived but held up, other reason | 7.0 % | +53 s | +22 s |
| Radio or mobilising problems | 3.6 % | -21 s | +7 s |
| On outside duty | 3.5 % | +47 s | +7 s |
| Weather | 2.6 % | +21 s | +12 s |
| Equipment defect | 1.2 % | +4 s | +73 s |
| At drills | 1.0 % | -16 s | -30 s |

Traffic calming shows no extra travel time compared with the baseline. Traffic and roadworks show a small one.

**Limitations**
- **The comparison understates delays.** LFB records a code, including "Not held up", almost only for first engines that
  take over 6 minutes and second engines that take over 8. So late trips are compared with other late trips, not
  with normal ones. First and second engines are compared separately, because their limits differ.
- 2,149,401 mobilisations have no code and are left out. Most were not late by this rule, or were third or later engines,
  which almost never get a code.
- Roadworks cannot be isolated, because the source puts them in one code with traffic.

## Group B: time patterns

### Q4: How are incidents spread over the day?
*`rpt_q04_hourly_profile`*

**Incidents peak in the early evening. Dwelling fires do so much more sharply than false alarms.**
- All incidents: highest at 18:00-18:59 (6.2 %), lowest at 05:00-05:59 (1.6 %).
- Dwelling fires peak at 19:00-19:59 (7.4 %), around the time many people cook.
- False alarms stay almost level from 10:00 to 20:59, between 5.2 % and 5.7 % per hour, and rise earlier in the
  morning than dwelling fires.

**Limitation:** the link with cooking is our interpretation. The data shows when fires happen, not why.

### Q5: Are fires seasonal?
*`rpt_q05_seasonality`*

**Outdoor fires are strongly seasonal. Dwelling fires hardly are.**
- Outdoor fires: 90 % above the daily average in July and 61 % below it in December.
- Dwelling fires: between 6 % below average (August) and 3 % above it (December). The only visible
  pattern is a small dip in August and September. Winter is not clearly higher than spring.

**Limitation:** averages over 2009-2025 hide differences between years, such as hot summers.

### Q6: How busy are stations at peak times and at night?
*`rpt_q06_station_load_by_hour`, `rpt_q06_station_peak_vs_night`, `rpt_q06_ground_load_by_hour`*

**All stations together send about 24 engines per hour in the afternoon and evening, and about 11 at night.**
- The busiest hour is 19:00-19:59 (27.9 engines), the quietest 05:00-05:59 (7.9).
- Soho is the busiest station, with 0.74 engines per hour in the afternoon. It also has the smallest gap between peak
  and night (1.9 times). Biggin Hill has the largest (3.7 times).
- Incidents need about the same number of engines at any time: 1.52 to 1.58 on average per six-hour period.

**Limitation:** this covers 2015-2025, after ten stations closed in 2014. The day is split into four fixed
periods of six hours. "Peak" is each station's busiest one, and night is 00:00-05:59.

## Group C: boroughs and Census data

With only 33 boroughs, these are correlations, not causes. Incident figures are averages of 2019-2023, the years
around the 2021 Census. The City of London has 8,583 residents but many workers, so results are shown with and
without it.

### Q7: Do more deprived boroughs have more incidents per 1,000 residents?
*`rpt_q07_deprivation`, `rpt_borough_correlations`*

**Not clearly across London, but there is a moderate link outside the centre.** The correlation is -0.23 with the City
of London and +0.24 without it.
- A few central boroughs have very high rates whatever their deprivation: City of London 125.1 incidents per 1,000
  residents, Westminster 39.6, and Kensington and Chelsea 26.4.
- These extremes hide a link elsewhere. Within Outer London the correlation is +0.49. Comparing ranks instead of values,
  which gives extremes less weight, it is +0.52 for all boroughs without the City.
- Harrow has the lowest rate (7.4).

**Limitation:** rates use residents only. Workers and visitors raise the number of incidents in central boroughs.

### Q8: Do boroughs with more social housing have more dwelling fires?
*`rpt_q08_social_housing`, `rpt_borough_correlations`*

**Yes, the link is strong: the correlation is +0.84, with or without the City of London.**
- Hackney has the most social housing (40.5 %) and the most dwelling fires (2.0 per 1,000 households per year).
- Richmond upon Thames has the fewest fires (0.9), with 12.1 % social housing.

- Part of the link is a difference between Inner and Outer London. Within Outer London it is +0.75, and within Inner
  London (without the City) only +0.47.

**Limitation:** this does not show that social housing causes fires. These boroughs may also differ in density,
building type and income.

### Q9: Which boroughs have the fewest cars, and does that affect attendance time?
*`rpt_q09_car_ownership`, `rpt_borough_correlations`*

**Fewer cars go together with faster arrival, but location probably explains much of it.** The correlation is -0.85
with the City of London and -0.84 without it.
- Most households without a car: City of London (77.2 %), Islington (66.9 %), Tower Hamlets (66.4 %).
- Fewest: Havering (21.5 %), where the mean attendance time is 354 s, compared with 285 s in Islington.
- Within Inner London (without the City) the correlation is only -0.33, and within Outer London -0.55.

**Limitation:** boroughs with few cars are mostly central, where stations are likely to be closer together. This data
cannot separate the two effects.

## Group D: resources

### Q10: How many engines are sent per type of incident?
*`rpt_q10_pumps_by_incident_type`, `rpt_q10_pumps_by_fire_property`*

**False alarms get 1.80 engines on average, fires 1.64 and special services 1.15.**
- Primary fires, the more serious ones, get the most: 2.07. Secondary fires (1.21) lower the average for all fires.
- Fires in non-residential buildings do **not** need more engines than dwelling fires: both average 2.3.

**Limitation:** 17,082 incidents without a recorded number of engines are left out.

### Q11: Which stations work most outside their home borough?
*`rpt_q11_out_of_borough`, `rpt_q11_out_of_borough_by_year`*

**Lambeth sends the most engines to other boroughs (35,715), and Shoreditch the largest share (66.9 %).**
- Across all stations, 28.2 % of engines go to another borough. This share rose from 20.7 % in 2009 to 33.2 % in 2025.
  Without the seven uncertain stations (see below) it is 24.9 %.
- Among stations with a clear home borough, Soho sends the most (28,597), and Chiswick the largest share (52.4 %).

**Limitation:** the source does not say which borough a station belongs to. We use the borough with the most incidents
in its station ground. For Lambeth, Shoreditch and five others that borough has under 60 % of the incidents, so their
figures say more about where boundaries run than about helping others. Ten stations closed in 2014 and mobilisations
without an incident record are left out.

### Q12: Which vehicle types are sent to which incidents?
*`rpt_q12_pump_order_by_type`*

**The data cannot answer this.** It covers fire engines (pumps) only and has no vehicle type for Pump, Aerial or FRU.
We checked the vehicle codes in all 18 years and found nothing that separates types.

What the data does show is the order of engines at the incident:
- 87.5 % of engines sent to special services are the first at the scene, against 64.8 % for fires and 57.8 % for false
  alarms.
- About 3 % of engines come from a station other than their own, for every type of incident.
