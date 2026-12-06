select
    organization_id, organization_name, organization_web_url, feed_id, feed_name,
    lpad(cast(feed_pref_id as varchar), 2, '0') as prefecture_code,
    feed_license_id, feed_license_url, feed_page_url, file_uid,
    cast(file_from_date as date) as file_from_date,
    cast(file_to_date as date) as file_to_date,
    cast(file_published_at as timestamptz) as file_published_at,
    url, sha256, bytes, media_type,
    cast(retrieved_at as timestamptz) as retrieved_at
from {{ ref('raw_feeds') }}
