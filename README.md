# Cobb Tracker
Tool that pulls meeting minutes for the local governments in Cobb County.

## The Problem

Each city in Cobb County, and the county itself, stores the minutes they hold for meetings
in different ways and the data is also presented very differently. Almost every city in the
county uses a different provider for the websites where they present this information to the 
public.

This makes it hard for average citizens and journalists to look through all of this info. 
There's no way to search for things you care about or follow up on events that took place
without just flat out remembering or manually searching by looking through a bunch of 
PDFs that may or may not have searchable text.

## A Solution

This tool allows us to take a bunch of PDF file links, feed them into a "downloader" 
and then upload these files to a [Paperless-ngx](https://docs.paperless-ngx.com/) server. The design allows websites to be pluggable.

Take for example Marietta's website and Smyrna's website. They both are run on completely different
platforms, but if we can get all of the links to all of the minutes files they have available we
can treat them like the same site. 

Once the PDFs are uploaded to Paperless-ngx, you can then search through them with key terms that appear in the minutes text, filter for certain dates, municipalities and types of meetings.

## Requirements
- Python 3.15
- A paperless-ngx server
- Docker/Podman

## Installation

``` 
git clone https://github.com/ABetterCobb/cobb-tracker.git
cd cobb-tracker
poetry install && poetry shell
```

## Usage 

```
usage: cobb-tracker [-h] [-m MUNICIPALITY] [-p] [--paperless-url PAPERLESS_URL] [--paperless-token PAPERLESS_TOKEN] [-a] [-f] [-v]

options:
  -h, --help            show this help message and exit
  -m MUNICIPALITY, --municipality MUNICIPALITY
                        The city that you want to download minutes for. This
                        includes Cobb.
  -p, --push-to-paperless
                        The existing minutes that you have will be converted
                        to text and pushed to a paperless
  --paperless-url PAPERLESS_URL
                        Override the Paperless-ngx URL
  --paperless-token PAPERLESS_TOKEN
                        Override the Paperless-ngx API token
  -a, --pull-all-cities
                        All cities will have their minutes downloaded
  -f, --force           Force rewriting of minutes files that already exist
  -v, --verbose         More information will be printed

```

## Configuration
The program supports multiple ways to configure the Paperless-ngx instance. The priority of configuration is:
1. Command-line arguments (`--paperless-url`, `--paperless-token`)
2. Environment variables (`COBB_TRACKER_PAPERLESS_URL`, `COBB_TRACKER_PAPERLESS_TOKEN`)
3. Configuration file (`~/.config/cobb_tracker/config.ini`), which also supports a `minutes_dir` option for the data directory.
4. Interactive prompt (if no configuration is found and the `-p` flag is used)

To use a specific instance, you can provide the credentials using any of the methods above.

## Current Limitations
This program is in early stages, there are a few things that are not yet implemented or may never be.

### Laserfische WebLink
Laserfische WebLink doesn't have permanent links to files, and instead download links are generated upon user request. In order for Laserfische to be scraped we essentially need to implemented a way to "walk down" the pseudo file system they have with a persistent user session. 

### PDFs need to have proper metadata associated with them
If for a given PDF and there is no date data, no meeting data, etc, you will have to make up data or the PDFs will not be unique when they are written to the filesystem.

## Authors
- Sam Foster
- Tyler Bigler
- Jared Borgese

## License
cobb-tracker is licensed under GPL 3.0.

## Acknowledgments
Philip James for presenting the core idea in [this video](https://www.youtube.com/watch?v=fHsMZ3cuMhU)
