-- One row per London borough. Census household totals differ by 1-2 between tables, so each
-- percentage uses the total of its own table.
select
    p.area_code as borough_code,
    p.area_name as borough_name,
    b.inner_outer_london,
    p.population,
    t.households,
    100 * c.households_no_car / c.households as pct_households_no_car,
    100 * t.households_social_rented / t.households as pct_social_rented,
    100 * (d.households - d.households_not_deprived) / d.households as pct_households_deprived,
    i.imd_average_score
from {{ ref('stg_census_population') }} p
left join {{ ref('stg_census_tenure') }} t on t.area_code = p.area_code
left join {{ ref('stg_census_cars') }} c on c.area_code = p.area_code
left join {{ ref('stg_census_deprivation') }} d on d.area_code = p.area_code
left join {{ ref('stg_deprivation_index') }} i on i.area_code = p.area_code
left join {{ ref('stg_borough_profiles') }} b on b.area_code = p.area_code
where p.area_code like 'E09%'
