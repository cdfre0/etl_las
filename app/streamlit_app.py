"""Dashboard that answers the 12 questions. It only reads the rpt_ tables in schema marts."""
import os
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GREY = "#666666"
# Light to dark, for categories with a natural order.
BLUE_STEPS = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
AREA_COLOURS = alt.Scale(domain=["Inner London", "Outer London"], range=[BLUE, ORANGE])
CITY = "City of London"
ALL, NO_CITY = "All 33 boroughs", "Without City of London"
TRAFFIC, ADDRESS = "Traffic, roadworks, etc", "Address incomplete/wrong"
INNER, OUTER = "Inner London without City", "Outer London"

st.set_page_config(page_title="London Fire Brigade", layout="wide")


# ---------- Data ----------

@st.cache_resource
def local_connection():
    sys.path.append(str(Path(__file__).resolve().parent.parent / "scripts"))
    from snowflake_connection import connect
    return connect()


@st.cache_data(ttl=3600)
def load(table: str) -> pd.DataFrame:
    query = f"select * from lfb_dev.marts.{table}"
    if "SNOWFLAKE_PRIVATE_KEY_PATH" in os.environ:
        df = local_connection().cursor().execute(query).fetch_pandas_all()
    else:
        from snowflake.snowpark.context import get_active_session
        df = get_active_session().sql(query).to_pandas()
    df.columns = df.columns.str.lower()
    for column in df.columns[df.dtypes == object]:
        try:
            df[column] = pd.to_numeric(df[column])
        except (ValueError, TypeError):
            pass
    return df


# ---------- Building blocks ----------

def question(number: int, title: str, answer: str) -> None:
    st.subheader(f"Q{number}: {title}", divider="gray")
    st.markdown(answer)


def limitation(text: str) -> None:
    st.caption(f"**Limitation:** {text}")


def data_table(df: pd.DataFrame, title: str = "Show the data") -> None:
    with st.expander(title):
        st.dataframe(df, hide_index=True)


def bars(df, value, label, value_title, tooltip, fmt=".1f", colour=None, step=26):
    """Horizontal bars, largest first, with the value at the tip."""
    low, high = min(df[value].min(), 0), max(df[value].max(), 0)
    room = 0.12 * (high - low)  # space for the labels
    domain = [low - room if low < 0 else 0, high + room]
    order = df.sort_values(value, ascending=False)[label].tolist()
    base = alt.Chart(df).encode(
        x=alt.X(f"{value}:Q", title=value_title, scale=alt.Scale(domain=domain, nice=False),
                axis=alt.Axis(tickCount=6)),
        y=alt.Y(f"{label}:N", title=None, sort=order, axis=alt.Axis(labelLimit=260)),
        tooltip=tooltip,
    )
    marks = base.mark_bar(size=16, cornerRadiusEnd=4, color=BLUE)
    if colour is not None:
        marks = marks.encode(color=colour)
    above = base.transform_filter(alt.datum[value] >= 0).mark_text(align="left", dx=5, color=GREY)
    below = base.transform_filter(alt.datum[value] < 0).mark_text(align="right", dx=-5, color=GREY)
    text = alt.Text(f"{value}:Q", format=fmt)
    return (marks + above.encode(text=text) + below.encode(text=text)).properties(
        height=alt.Step(step))


def lines(df, x, y, series, colours, tooltip, order_by):
    """One line per series, with a point on hover."""
    # Snowflake returns rows in any order, and a line connects its points in row order.
    df = df.sort_values([series, order_by])
    hover = alt.selection_point(fields=[x.shorthand.split(":")[0]], nearest=True,
                                on="pointerover", empty=False)
    base = alt.Chart(df).encode(
        x=x, y=y, color=alt.Color(f"{series}:N", title=None, scale=colours,
                                  legend=alt.Legend(orient="top")),
        tooltip=tooltip)
    return (base.mark_line(strokeWidth=2, strokeCap="round", strokeJoin="round")
            + base.mark_point(size=80, filled=True).encode(
                opacity=alt.condition(hover, alt.value(1), alt.value(0))).add_params(hover)
            ).properties(height=340)


def scatter(df, x, x_title, y, y_title, colour=None):
    chart = alt.Chart(df).encode(
        x=alt.X(f"{x}:Q", title=x_title, scale=alt.Scale(zero=False, padding=20),
                axis=alt.Axis(tickCount=8)),
        y=alt.Y(f"{y}:Q", title=y_title, scale=alt.Scale(zero=False, padding=20)),
        tooltip=[alt.Tooltip("borough_name", title="Borough"),
                 alt.Tooltip(x, title=x_title, format=".1f"),
                 alt.Tooltip(y, title=y_title, format=".2f")])
    points = chart.mark_circle(size=110, opacity=1, stroke="white", strokeWidth=2, color=BLUE)
    if colour is not None:
        points = points.encode(color=colour)
    # Name only the extremes; the tooltip and the table have the rest.
    lowest = df.loc[[df[y].idxmin()]]
    others = df.loc[[df[x].idxmin(), df[x].idxmax(), df[y].idxmax()]].drop_duplicates()
    others = others[others.borough_name != lowest.borough_name.iloc[0]]
    above = chart.mark_text(dy=-13, color=GREY).encode(text="borough_name:N").properties(data=others)
    below = chart.mark_text(dy=14, color=GREY).encode(text="borough_name:N").properties(data=lowest)
    return (points + above + below).properties(height=380)


def correlation(number: int, scope: str, column: str = "correlation") -> str:
    df = load("rpt_borough_correlations")
    return f"{df[(df.question == f'Q{number}') & (df.scope == scope)][column].iloc[0]:+.2f}"


def year_axis():
    return alt.X("year:Q", title=None, scale=alt.Scale(domain=[2009, 2025], nice=False),
                 axis=alt.Axis(format="d", grid=False, tickCount=9))


def hour_axis():
    return alt.X("call_hour:Q", title="Hour of the call",
                 scale=alt.Scale(domain=[0, 23]),
                 axis=alt.Axis(values=list(range(0, 24, 3)), grid=False))


# ---------- Page ----------

st.title("London Fire Brigade: 12 questions")
st.markdown(
    "Incidents and fire engines from January 2009 to September 2026, combined with Census 2021, "
    "deprivation and borough data.")
st.info(
    "**Attendance time** is the time until the first fire engine arrives. It is capped "
    "at 1,200 seconds (20 minutes): longer times seem to be left out of the source, so averages are slightly too low. "
    "7.4 % of incidents have no attendance time and are left out of Q1, Q2 and Q9.")

tab_a, tab_b, tab_c, tab_d = st.tabs(
    ["A: Response times", "B: Time patterns", "C: Boroughs and Census", "D: Resources"])

with tab_a:
    # Q1
    yearly, trend = load("rpt_q01_attendance_by_borough_year"), load("rpt_q01_attendance_trend")
    london = (yearly.assign(total=yearly.mean_attendance_seconds * yearly.incidents)
              .groupby("year")[["total", "incidents"]].sum())
    london = london.total / london.incidents
    question(1, "How has attendance time changed per borough over 15 years?",
             f"**No steady 15-year trend, but nearly every borough has become slower since 2021.** "
             f"London's mean was {london[2011]:.0f} s in 2011, {london[2015]:.0f} s in 2015, "
             f"{london[2020]:.0f} s in 2020 and {london[2025]:.0f} s in 2025. "
             f"From 2021 to 2025, {(trend.slope_5_years > 0).sum()} of 33 boroughs trend slower.")
    p90 = yearly.pivot(index="borough_name", columns="year", values="p90_attendance_seconds")
    st.markdown(f"The slow cases got slower too: the 90th percentile, the time that one in ten incidents exceeds, "
                f"was higher in 2025 than in 2021 in {(p90[2025] > p90[2021]).sum()} of 33 boroughs.")
    names = sorted(yearly.borough_name.unique())
    borough = st.selectbox("Borough", names, index=names.index("Camden"))
    chosen_years = yearly[yearly.borough_name == borough]
    compared = pd.concat([
        chosen_years[["year", column]].rename(columns={column: "seconds"}).assign(series=label)
        for column, label in (("mean_attendance_seconds", "Borough, mean"),
                              ("p90_attendance_seconds", "Borough, 90th percentile"))
    ] + [london.rename("seconds").reset_index().assign(series="London, mean")])
    st.altair_chart(lines(
        compared, year_axis(),
        alt.Y("seconds:Q", title="Attendance time (s)", scale=alt.Scale(zero=False)),
        "series", alt.Scale(domain=["Borough, mean", "London, mean", "Borough, 90th percentile"],
                            range=[BLUE, ORANGE, AQUA]),
        [alt.Tooltip("series", title="Area"), alt.Tooltip("year", title="Year"),
         alt.Tooltip("seconds", title="Seconds", format=".0f")], order_by="year"))
    period = st.radio("Trend per borough", ["2011-2025", "2021-2025"], horizontal=True)
    slope = "slope_15_years" if period == "2011-2025" else "slope_5_years"
    st.altair_chart(bars(
        trend, slope, "borough_name", "Change in seconds per year (positive = slower)",
        [alt.Tooltip("borough_name", title="Borough"),
         alt.Tooltip(slope, title="Seconds per year", format="+.2f"),
         alt.Tooltip("r2_15_years", title="R² 2011-2025", format=".2f")], "+.1f", step=20))
    fits = trend.nlargest(4, "r2_15_years").borough_name
    limitation(f"a straight line describes the ups and downs of 15 years poorly. It fits best in "
               f"{', '.join(fits)}. Ten stations closed in January 2014, just before the rise of 2014-2015; "
               f"that does not prove the cause. 2020 and 2021 were unusual because of the pandemic.")
    data_table(yearly)

    # Q2
    target = load("rpt_q02_target_by_area")
    overall = target.groupby("inner_outer_london")[["incidents_within_target", "incidents"]].sum()
    overall = 100 * overall.incidents_within_target / overall.incidents
    question(2, "What share of incidents meets the 6-minute target?",
             f"**Inner London meets it far more often: {overall['Inner London']:.1f} % against "
             f"{overall['Outer London']:.1f} % in Outer London** over the whole period.")
    st.altair_chart(lines(
        target[target.year < 2026], year_axis(),
        alt.Y("pct_within_target:Q", title="Within 6 minutes (%)", scale=alt.Scale(domain=[50, 90])),
        "inner_outer_london", AREA_COLOURS,
        [alt.Tooltip("inner_outer_london", title="Area"), alt.Tooltip("year", title="Year"),
         alt.Tooltip("pct_within_target", title="Within target (%)", format=".1f")], order_by="year"))
    limitation("boroughs are grouped as in the London Borough Profiles. Another official grouping "
               "places Greenwich, Haringey and Newham differently. The vertical axis starts at 50 %, "
               "and 2026 is not drawn because it is incomplete.")
    data_table(target)

    # Q3
    delays = load("rpt_q03_delay_reasons")
    reasons = delays[delays.extra_travel_seconds.notna()].copy()
    named = reasons.set_index("delay_description")
    traffic = named.loc[TRAFFIC]
    by_engine = load("rpt_q03_delay_reasons_by_engine")
    extra = by_engine.set_index(["engine", "delay_description"]).extra_travel_seconds
    question(3, "What causes delays, and how much travel time do they add?",
             f"**Traffic is the most common recorded reason ({traffic.pct_of_delays:.0f} %), and a wrong or incomplete "
             f"address costs the most time ({extra['1st engine', ADDRESS]:+.0f} s for the first engine, "
             f"{extra['2nd engine', ADDRESS]:+.0f} s for the second).** Traffic adds "
             f"{extra['1st engine', TRAFFIC]:.0f} s and {extra['2nd engine', TRAFFIC]:.0f} s.")
    left, right = st.columns(2)
    tips = [alt.Tooltip("delay_description", title="Reason"),
            alt.Tooltip("mobilisations", title="Engines", format=","),
            alt.Tooltip("pct_of_delays", title="Share of delays (%)", format=".1f")]
    left.markdown("**How often**")
    left.altair_chart(bars(reasons, "pct_of_delays", "delay_description",
                           "Share of recorded delays (%)", tips))
    engine = right.radio("**Extra time for**", ["1st engine", "2nd engine"], horizontal=True)
    one_engine = by_engine[(by_engine.engine == engine) & by_engine.extra_travel_seconds.notna()]
    right.altair_chart(bars(one_engine, "extra_travel_seconds", "delay_description",
                            "Extra travel time compared with 'Not held up' (s)",
                            [alt.Tooltip("delay_description", title="Reason"),
                             alt.Tooltip("mobilisations", title="Engines", format=","),
                             alt.Tooltip("extra_travel_seconds", title="Extra seconds", format="+.1f")],
                            "+.0f"))
    limitation("this understates delays. LFB records a code, including 'Not held up', almost only for first engines "
               "over 6 minutes and second engines over 8, so late trips are compared with other late trips. "
               f"{delays[delays.delay_code_id.isna()].mobilisations.sum():,.0f} trips without a code are left out. "
               "Roadworks cannot be isolated, because they share a code with traffic.")
    data_table(delays.drop(columns=["mean_travel_seconds", "extra_travel_seconds"]))
    data_table(by_engine, "Show the data per engine")

with tab_b:
    # Q4
    hourly = load("rpt_q04_hourly_profile")
    peaks = hourly.loc[hourly.groupby("incident_type").pct_of_type.idxmax()].set_index("incident_type")
    question(4, "How are incidents spread over the day?",
             f"**Incidents peak in the early evening, and dwelling fires do so more sharply.** All incidents "
             f"peak at {peaks.call_hour['All incidents']}:00 ({peaks.pct_of_type['All incidents']:.1f} %) and "
             f"dwelling fires at {peaks.call_hour['Dwelling fires']}:00 "
             f"({peaks.pct_of_type['Dwelling fires']:.1f} %). False alarms stay almost level from 10:00 "
             f"to 21:00.")
    st.altair_chart(lines(
        hourly, hour_axis(), alt.Y("pct_of_type:Q", title="Share of the day's incidents (%)"),
        "incident_type", alt.Scale(domain=["All incidents", "Dwelling fires", "False alarms"],
                                   range=[BLUE, ORANGE, AQUA]),
        [alt.Tooltip("incident_type", title="Type"), alt.Tooltip("hour_label", title="Hour"),
         alt.Tooltip("pct_of_type", title="Share (%)", format=".1f"),
         alt.Tooltip("incidents", title="Incidents", format=",")], order_by="call_hour"))
    limitation("the data shows when fires happen, not why.")
    data_table(hourly)

    # Q5
    seasons = load("rpt_q05_seasonality")
    index = seasons.set_index(["fire_type", "month"]).seasonal_index
    question(5, "Are fires seasonal?",
             f"**Outdoor fires are strongly seasonal; dwelling fires hardly are.** Outdoor fires are "
             f"{index['Outdoor fires', 7] - 100:.0f} % above average in July and "
             f"{100 - index['Outdoor fires', 12]:.0f} % below it in December. Dwelling fires stay between "
             f"{index['Dwelling fires'].min():.0f} and {index['Dwelling fires'].max():.0f}, where 100 is "
             f"average.")
    months = list(seasons.sort_values("month").month_name.unique())
    average = alt.Chart(pd.DataFrame({"y": [100]})).mark_rule(
        strokeDash=[6, 4], strokeWidth=1.5, color=GREY).encode(y="y:Q")
    st.altair_chart(average + lines(
        seasons, alt.X("month_name:O", title=None, sort=months, axis=alt.Axis(labelAngle=0)),
        alt.Y("seasonal_index:Q", title="Fires per day (yearly average = 100)"),
        "fire_type", alt.Scale(domain=["Outdoor fires", "Dwelling fires"], range=[BLUE, ORANGE]),
        [alt.Tooltip("fire_type", title="Type"), alt.Tooltip("month_name", title="Month"),
         alt.Tooltip("seasonal_index", title="Index", format=".0f"),
         alt.Tooltip("avg_fires_per_month", title="Fires per month", format=",.0f")], order_by="month"))
    limitation("averages over 2009-2025 hide differences between years, such as hot summers. The dashed "
               "line is the yearly average.")
    data_table(seasons)

    # Q6
    load_by_hour, peak = load("rpt_q06_station_load_by_hour"), load("rpt_q06_station_peak_vs_night")
    ground = load("rpt_q06_ground_load_by_hour")
    periods = load_by_hour.groupby("day_period").pumps_per_day.sum() / 6
    busiest = peak.loc[peak.peak_pumps_per_hour.idxmax()]
    question(6, "How busy are stations at peak times and at night?",
             f"**All stations together send about {periods['Evening']:.0f} engines per hour in the evening and "
             f"{periods['Night']:.0f} at night.** The busiest station is {busiest.station_name}, with "
             f"{busiest.peak_pumps_per_hour:.2f} engines per hour at its peak.")
    station = st.selectbox("Station", ["All stations", *sorted(load_by_hour.station_name.unique())])
    if station != "All stations":
        load_by_hour = load_by_hour[load_by_hour.station_name == station]
        ground = ground[ground.station_name == station]
    chosen = load_by_hour.groupby(["call_hour", "hour_label"], as_index=False).pumps_per_day.sum()
    per_period = chosen.assign(period=chosen.call_hour // 6).groupby("period").pumps_per_day.sum() / 6
    one, two, three = st.columns(3)
    one.metric("Engines per hour, busiest period", f"{per_period.max():.2f}")
    two.metric("Engines per hour, night (0:00-5:59)", f"{per_period[0]:.2f}")
    three.metric("Engines attending per incident", f"{ground.pumps_attending.sum() / ground.incidents_with_pumps.sum():.2f}")
    st.altair_chart(alt.Chart(chosen).mark_bar(size=18, cornerRadiusEnd=4, color=BLUE).encode(
        x=alt.X("call_hour:O", title="Hour of the call", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("pumps_per_day:Q", title="Engines sent per day in this hour"),
        tooltip=[alt.Tooltip("hour_label", title="Hour"),
                 alt.Tooltip("pumps_per_day", title="Engines per day", format=".2f")],
    ).properties(height=300))
    limitation("covers 2015-2025, after ten stations closed in 2014. The day is split into four fixed periods of six "
               "hours, starting at midnight; the busiest one is shown. Engines sent are counted for the station "
               "that sends them; engines per incident for the area where the incident happened.")
    data_table(peak)

with tab_c:
    st.warning(
        "With only 33 boroughs, these charts show **correlation, not causation**. Incident figures are "
        "averages of 2019-2023, around the 2021 Census.")
    with_city = st.checkbox(
        "Include the City of London (8,583 residents, but many workers)", value=False)

    def boroughs(table):
        df = load(table)
        return df if with_city else df[df.borough_name != CITY]

    # Q7
    question(7, "Do more deprived boroughs have more incidents per 1,000 residents?",
             f"**Not clearly across London, but there is a moderate link outside the centre.** The correlation is "
             f"{correlation(7, ALL)} with the City of London and {correlation(7, NO_CITY)} without it. A few central "
             f"boroughs have very high rates whatever their deprivation. Within Outer London it is "
             f"{correlation(7, OUTER)}.")
    st.altair_chart(scatter(boroughs("rpt_q07_deprivation"), "imd_average_score",
                            "Deprivation score (higher = more deprived)", "incidents_per_1000_residents",
                            "Incidents per 1,000 residents per year"))
    limitation("rates use residents only. Workers and visitors raise the number of incidents in central "
               "boroughs.")
    data_table(load("rpt_q07_deprivation"))

    # Q8
    question(8, "Do boroughs with more social housing have more dwelling fires?",
             f"**Yes, the link is strong.** The correlation is {correlation(8, ALL)} with the City of London and "
             f"{correlation(8, NO_CITY)} without it. Part of it is a difference between Inner and Outer London: within "
             f"Outer London it is {correlation(8, OUTER)}, within Inner London without the City only {correlation(8, INNER)}.")
    st.altair_chart(scatter(boroughs("rpt_q08_social_housing"), "pct_social_rented",
                            "Households in social housing (%)", "dwelling_fires_per_1000_households",
                            "Dwelling fires per 1,000 households per year"))
    limitation("this does not show that social housing causes fires. These boroughs may also differ in "
               "density, building type and income.")
    data_table(load("rpt_q08_social_housing"))

    # Q9
    question(9, "Which boroughs have the fewest cars, and does that affect attendance time?",
             f"**Fewer cars go together with faster arrival, but location probably explains much of it.** The "
             f"correlation is {correlation(9, ALL)} with the City of London and {correlation(9, NO_CITY)} without it, but "
             f"only {correlation(9, INNER)} within Inner London (without the City) and {correlation(9, OUTER)} within Outer London.")
    st.altair_chart(scatter(boroughs("rpt_q09_car_ownership"), "pct_households_no_car",
                            "Households without a car (%)", "mean_attendance_seconds",
                            "Mean attendance time (s)",
                            alt.Color("inner_outer_london:N", title=None, scale=AREA_COLOURS,
                                      legend=alt.Legend(orient="top"))))
    limitation("boroughs with few cars are mostly central, where stations are likely to be closer together. "
               "This data cannot separate the two effects.")
    data_table(load("rpt_q09_car_ownership"))

with tab_d:
    # Q10
    types, properties = load("rpt_q10_pumps_by_incident_type"), load("rpt_q10_pumps_by_fire_property")
    groups = types.groupby("incident_group")[["pumps_attending", "incidents"]].sum()
    groups = groups.pumps_attending / groups.incidents
    by_property = properties.set_index("property_category").mean_pumps
    question(10, "How many engines are sent per type of incident?",
             f"**False alarms get {groups['False Alarm']:.2f} engines on average, fires {groups['Fire']:.2f} "
             f"and special services {groups['Special Service']:.2f}.** Fires in non-residential buildings do "
             f"not need more engines ({by_property['Non Residential']:.1f}) than dwelling fires "
             f"({by_property['Dwelling']:.1f}).")
    left, right = st.columns(2)
    common = types[types.incidents >= 100].assign(
        label=lambda d: d.stop_code_description.replace({"AFA": "Automatic fire alarm"}))
    left.markdown("**By type of incident**")
    left.altair_chart(bars(common, "mean_pumps", "label", "Mean number of engines",
                           [alt.Tooltip("label", title="Type"),
                            alt.Tooltip("incident_group", title="Group"),
                            alt.Tooltip("mean_pumps", title="Mean engines", format=".2f"),
                            alt.Tooltip("incidents", title="Incidents", format=",")], ".2f"))
    right.markdown("**Fires, by property**")
    right.altair_chart(bars(properties, "mean_pumps", "property_category", "Mean number of engines",
                            [alt.Tooltip("property_category", title="Property"),
                             alt.Tooltip("mean_pumps", title="Mean engines", format=".2f"),
                             alt.Tooltip("fires", title="Fires", format=",")], ".2f"))
    limitation("incidents without a recorded number of engines are left out, and types with under 100 "
               "incidents are only in the table. Aircraft, boats and rail vehicles have few fires.")
    data_table(types)

    # Q11
    outside = load("rpt_q11_out_of_borough")
    by_year = load("rpt_q11_out_of_borough_by_year").set_index("year").pct_outside
    most, share = (outside.loc[outside[c].idxmax()] for c in ("mobilisations_outside", "pct_outside"))
    question(11, "Which stations work most outside their home borough?",
             f"**{most.station_name} sends the most engines to other boroughs "
             f"({most.mobilisations_outside:,.0f}), and {share.station_name} the largest share "
             f"({share.pct_outside:.1f} %).** Across all stations it is "
             f"{100 * outside.mobilisations_outside.sum() / outside.mobilisations.sum():.1f} %, "
             f"up from {by_year[2009]:.1f} % in 2009 to {by_year[2025]:.1f} % in 2025.")
    measure = st.radio("Show", ["Number of engines", "Share of engines"], horizontal=True)
    column, title, fmt = (("mobilisations_outside", "Engines sent to other boroughs", ",.0f")
                          if measure == "Number of engines"
                          else ("pct_outside", "Engines sent to other boroughs (%)", ".1f"))
    top = outside.nlargest(15, column).assign(
        certainty=lambda d: d.is_home_borough_uncertain.map(
            {True: "Home borough uncertain", False: "Clear home borough"}))
    st.altair_chart(bars(
        top, column, "station_name", title,
        [alt.Tooltip("station_name", title="Station"),
         alt.Tooltip("home_borough_name", title="Home borough"),
         alt.Tooltip("mobilisations_outside", title="Engines outside", format=","),
         alt.Tooltip("pct_outside", title="Share outside (%)", format=".1f")], fmt,
        alt.Color("certainty:N", title=None, legend=alt.Legend(orient="top"),
                  scale=alt.Scale(domain=["Clear home borough", "Home borough uncertain"],
                                  range=[BLUE, ORANGE]))))
    limitation("the source does not say which borough a station belongs to. We use the borough with the most "
               "incidents in the station's area, and call it uncertain below 60 %. Ten stations closed in "
               "2014 and engines without an incident record are left out. The chart shows the top 15.")
    data_table(outside)

    # Q12
    order = load("rpt_q12_pump_order_by_type")
    question(12, "Which vehicle types are sent to which incidents?",
             "**The data cannot answer this.** It covers fire engines (pumps) only and has no vehicle type "
             "that separates pumps, aerials and rescue units. The charts show what the data does contain: "
             "the order in which engines arrived, and how many came from another station than their own "
             f"(about {100 * order[order.deployed_from_location == 'Other Station'].mobilisations.sum() / order.mobilisations.sum():.0f} % for every type of incident).")
    left, right = st.columns([3, 2])
    positions = ["1st", "2nd", "3rd", "4th or later"]
    by_position = order.groupby(["incident_group", "pump_position"], as_index=False).pct_of_group.sum()
    by_position["rank"] = by_position.pump_position.map(positions.index)
    left.markdown("**Order of arrival**")
    left.altair_chart(alt.Chart(by_position).mark_bar(size=22, stroke="white", strokeWidth=2).encode(
        x=alt.X("pct_of_group:Q", title="Share of engines sent (%)", scale=alt.Scale(domain=[0, 100]),
                axis=alt.Axis(tickCount=5)),
        y=alt.Y("incident_group:N", title=None),
        color=alt.Color("pump_position:N", title="Engine", sort=positions,
                        scale=alt.Scale(domain=positions, range=BLUE_STEPS),
                        legend=alt.Legend(orient="top")),
        order="rank:Q",
        tooltip=[alt.Tooltip("incident_group", title="Incident"),
                 alt.Tooltip("pump_position", title="Engine"),
                 alt.Tooltip("pct_of_group", title="Share (%)", format=".1f")],
    ).properties(height=alt.Step(40)))
    origin = order[order.deployed_from_location == "Other Station"].groupby(
        "incident_group", as_index=False).pct_of_group.sum()
    right.markdown("**Sent from another station**")
    right.altair_chart(bars(origin, "pct_of_group", "incident_group", "Share of engines sent (%)",
                            [alt.Tooltip("incident_group", title="Incident"),
                             alt.Tooltip("pct_of_group", title="From another station (%)", format=".1f")],
                            step=40))
    data_table(order)
