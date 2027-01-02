-- Q10: fire engines per fire, by property category.
select
    p.property_category,
    count(*) as fires,
    avg(f.num_pumps_attending) as mean_pumps,
    median(f.num_pumps_attending) as median_pumps
from {{ ref('fct_incident') }} f
join {{ ref('dim_incident_type') }} t on t.incident_type_key = f.incident_type_key
join {{ ref('dim_property') }} p on p.property_key = f.property_key
where t.incident_group = 'Fire' and f.num_pumps_attending is not null
group by 1
