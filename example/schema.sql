CREATE TABLE legislators (
  --! Current members of the United States Congress, including senators,
  --! representatives, and delegates. One row per legislator.
  --! @source https://github.com/unitedstates/congress-legislators
  --! @license CC0-1.0

  --- The Bioguide alphanumeric ID for this legislator, used as the primary key.
  --- From http://bioguide.congress.gov. Note that at one time some legislators
  --- (women who had changed their name when they got married) had two entries
  --- on the Bioguide website. Only one Bioguide ID is included here.
  --- @example 'C000127'
  id TEXT PRIMARY KEY,

  --- The legislator's full official name as it appears on House.gov or Senate.gov.
  --- @example 'Maria Cantwell'
  name_official_full TEXT,

  --- The legislator's first name. Many people go by a different name than their
  --- legal first name; this field uses the recognizable name as it appears on
  --- official congressional websites.
  --- @example 'Maria'
  name_first TEXT,

  --- The legislator's last name. May include non-ASCII characters.
  --- @example 'Cantwell'
  name_last TEXT,

  --- The legislator's middle name or middle initial (with period).
  name_middle TEXT,

  --- A suffix on the legislator's name, such as "Jr." or "III", only if used
  --- in official contexts.
  name_suffix TEXT,

  --- The legislator's nickname when used as a common alternative to their first name.
  name_nickname TEXT,

  --- The legislator's birthday, in YYYY-MM-DD format.
  --- @example '1958-10-13'
  bio_birthday TEXT,

  --- The legislator's gender, either "M" or "F".
  --- @value 'M'
  --- @value 'F'
  bio_gender TEXT,

  --- The numeric ID for this legislator on https://www.govtrack.us.
  --- @example 300018
  id_govtrack INTEGER,

  --- The numeric ID for this legislator on http://thomas.gov. Stored as text
  --- with leading zeros preserved.
  --- @example '00172'
  id_thomas TEXT,

  --- The alphanumeric ID found in Senate roll call votes on senate.gov.
  --- Only present for senators.
  --- @example 'S275'
  id_lis TEXT,

  --- The alphanumeric ID for this legislator on OpenSecrets.org.
  --- @example 'N00007836'
  id_opensecrets TEXT,

  --- The numeric ID for this legislator on VoteSmart.org.
  --- @example 27122
  id_votesmart INTEGER,

  --- A JSON array of FEC IDs for this legislator.
  --- @example '["S8WA00194","H2WA01054"]'
  id_fec TEXT,

  --- The numeric ID for this legislator on C-SPAN's video website.
  --- @example 26137
  id_cspan INTEGER,

  --- The Wikipedia page name for the person (spaces, not underscores).
  --- @example 'Maria Cantwell'
  id_wikipedia TEXT,

  --- The numeric ID on http://history.house.gov. Present only for House members.
  --- @example 10608
  id_house_history INTEGER,

  --- The Ballotpedia page name for the person.
  --- @example 'Maria Cantwell'
  id_ballotpedia TEXT,

  --- The numeric ID on maplight.org.
  --- @example 544
  id_maplight INTEGER,

  --- The ICPSR numeric ID from Keith Poole's VoteView.com, originally based on
  --- an ID system by the Interuniversity Consortium for Political and Social Research.
  --- @example 39310
  id_icpsr INTEGER,

  --- The Wikidata ID for the person.
  --- @details https://www.wikidata.org/wiki/Wikidata:Identifiers
  --- @example 'Q22250'
  id_wikidata TEXT,

  --- Google's Knowledge Graph entity ID.
  --- @details https://developers.google.com/knowledge-graph/
  --- @example 'kg:/m/01x68t'
  id_google_entity_id TEXT,

  --- The pictorial directory numeric ID, if available.
  --- @example 13398
  id_pictorial INTEGER
);


CREATE TABLE legislator_terms (
  --! Individual terms served by current legislators. One row per term, including
  --! historical terms for currently-serving members. A legislator may have served
  --! multiple terms across chambers.
  --! @source https://github.com/unitedstates/congress-legislators

  --- The Bioguide ID of the legislator who served this term.
  legislator_id TEXT REFERENCES legislators(id),

  --- The type of term: "sen" for Senate or "rep" for House of Representatives
  --- (includes delegates and resident commissioners).
  --- @value 'sen'
  --- @value 'rep'
  type TEXT,

  --- The start date of the term in YYYY-MM-DD format. Since 1935, regularly
  --- elected terms begin on January 3 of odd-numbered years.
  --- @example '2025-01-03'
  start TEXT,

  --- The end date of the term in YYYY-MM-DD format.
  --- @example '2031-01-03'
  [end] TEXT,

  --- The two-letter uppercase USPS state abbreviation.
  --- @example 'WA'
  state TEXT,

  --- For House members, the congressional district number. 0 for at-large districts.
  --- NULL for senators.
  --- @example 1
  district INTEGER,

  --- For senators, the class of the Senate seat (1, 2, or 3), which determines
  --- the election cycle. NULL for representatives.
  --- @value 1
  --- @value 2
  --- @value 3
  class INTEGER,

  --- The political party of the legislator during this term. If the legislator
  --- changed parties, this is the most recent party held and party_affiliations
  --- will be set. National party names are used (e.g. "Democrat" not
  --- "Democratic Farmer Labor").
  --- @example 'Democrat'
  party TEXT,

  --- For independents, the party the legislator caucuses with. Omitted if the
  --- legislator caucuses with their own party. Determines committee seniority.
  --- @example 'Democrat'
  caucus TEXT,

  --- How the legislator came to office, if not through a general election.
  --- @value 'appointment'
  --- @value 'special-election'
  how TEXT,

  --- The URL of the legislator's official website. Only valid for current terms.
  --- @example 'https://www.cantwell.senate.gov'
  url TEXT,

  --- Mailing address for the legislator's Washington DC office.
  --- @example '511 Hart Senate Office Building Washington DC 20510'
  address TEXT,

  --- DC office phone number.
  --- @example '202-224-3441'
  phone TEXT,

  --- DC office fax number.
  --- @example '202-228-0514'
  fax TEXT,

  --- URL for the legislator's contact/email form.
  --- @example 'https://www.cantwell.senate.gov/public/index.cfm/email-maria'
  contact_form TEXT,

  --- Name of the DC office building and room number.
  --- @example '511 Hart Senate Office Building'
  office TEXT,

  --- For senators, their rank in the state delegation: "senior" or "junior".
  --- @value 'senior'
  --- @value 'junior'
  state_rank TEXT,

  --- URL to the official website's RSS feed. Only valid for current terms.
  --- @example 'http://www.cantwell.senate.gov/public/index.cfm/rss/feed'
  rss_url TEXT,

  --- How the term ended, if it ended early.
  --- @value 'special-election'
  --- @value 'resignation'
  [end-type] TEXT,

  --- JSON array of party affiliation changes during the term, if the legislator
  --- switched parties. Each entry has start, end, and party fields.
  --- @example '[{"start":"2019-01-03","end":"2019-07-03","party":"Republican"}]'
  party_affiliations TEXT
);
