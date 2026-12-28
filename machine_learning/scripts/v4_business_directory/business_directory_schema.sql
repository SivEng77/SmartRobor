pragma foreign_keys=on;
create table provinces(code integer primary key,province text unique,km text unique);
create table businesses(id text primary key,source text,source_id text,registration_id text unique,legal_type text,registration_status text,registered_date text,collected text,updated text,source_url text,operating_status text default 'UNVERIFIED',unique(source,source_id));
create table names(id text references businesses,language text,name text,normalized text,primary key(id,language));
create table locations(id text references businesses,province text,district text,commune text,latitude real,longitude real,location_precision text,primary key(id),check((latitude is null and longitude is null and location_precision not in ('MAPPED_LOCATION','VERIFIED_GPS')) or (latitude is not null and longitude is not null and latitude between -90 and 90 and longitude between -180 and 180 and location_precision in ('MAPPED_LOCATION','VERIFIED_GPS'))));
create table activities(id text references businesses,role text,code text,description text,url text,primary key(id,role,code,description));
create table mappings(code text,description text,category text,subcategory text,method text,confidence text,review_status text,primary key(code,description,category,subcategory));
create table categories(id text references businesses,category text,subcategory text,primary key(id,category,subcategory));
create table possible_duplicates(id text primary key references businesses,possible_original text);
create table matches(moc text references businesses,osm text references businesses,score real,evidence text,status text,primary key(moc,osm));
create unique index one_parent on matches(osm) where status='VERIFIED_MATCH';
create table reviews(seq integer primary key,moc text,osm text,decision text,reviewed_at text default current_timestamp,foreign key(moc,osm) references matches);
create view branches as select moc as company_id,osm as location_id from matches where status='VERIFIED_MATCH';
create index name_idx on names(normalized);
create index admin_idx on locations(province,district,commune);
create index gps_idx on locations(latitude,longitude);
create index cat_idx on categories(category,subcategory,id);
create index src_idx on businesses(source,registration_status,registered_date);
create index osm_idx on matches(osm,status);
create index state_idx on matches(status,score);
create view directory as select b.*,(select possible_original from possible_duplicates where id=b.id) possible_duplicate_of,l.province,l.district,l.commune,l.latitude,l.longitude,l.location_precision,en.name name_en,km.name name_km,local.name local_name,
(select group_concat(distinct category) from categories where id=b.id) categories,
coalesce((select status from matches where moc=b.id or osm=b.id order by case status when 'VERIFIED_MATCH' then 1 when 'HIGH_CONFIDENCE_CANDIDATE' then 2 when 'MANUAL_REVIEW' then 3 else 4 end limit 1),'UNMATCHED') match_status
from businesses b join locations l using(id) left join names en on en.id=b.id and en.language='en' left join names km on km.id=b.id and km.language='km' left join names local on local.id=b.id and local.language='local';

create table source_evidence(id text primary key references businesses,company_ref text,website_host text);
create table dataset_versions(source text primary key,path text,license text);
insert into dataset_versions values('MoC','datasets/raw/companies.sqlite','Partial registry. Check reuse rights'),('OSM','datasets/v3/source/cambodia-261218.osm (1).pbf','ODbL © OpenStreetMap contributors');
create table supplier_profiles(company_id text primary key references businesses,verification text default 'UNVERIFIED',verified_at text);
create table ownership_claims(claim_id text primary key,company_id text references businesses,private_account_ref text,status text);
create table product_categories(id text primary key,label text);
create table supplier_products(id text primary key,company_id text references supplier_profiles,location_id text references locations,category_id text references product_categories,label text,minimum_units integer check(minimum_units>0),wholesale_minor integer check(wholesale_minor>=0),currency text);
create table quotation_requests(id text primary key,product_id text references supplier_products,units integer check(units>0),requester_ref text);
create table quotations(id text primary key,request_id text references quotation_requests,total_minor integer check(total_minor>=0),currency text,valid_until text);
