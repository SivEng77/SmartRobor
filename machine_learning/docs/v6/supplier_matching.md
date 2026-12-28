# Supplier Matching

POST /api/v6/suppliers accepts business_id, optional keyword, profile and page. A supplied Khmer or English keyword replaces the default terms. Coffee includes beans via coffee terms, milk, packaging, furniture and maintenance. Clothing, restaurant and vehicle repair have related search terms. Other categories fall back to their ID words. Refine searches for equipment or specific products.

Queries use parameterized substring matching against public names, activity descriptions and tags, with optional province and district equality filters. Ten rows per source per page are returned in ID order. MoC and OSM records remain separate. Examine matched, location_precision, operating_status and source_url. A directory hit may be a retailer or competitor. Independently verify the product, business status, price and delivery terms.
