
## Target Classification

### Website
Books to Scrape: https://books.toscrape.com/

### Why this website?
Books to Scrape is a fictional bookstore provided by ToScrape specifically for people learning web scraping and testing scraping technologies. It is a public practice sandbox.

### Scraping scope
This project will collect data from the first three catalogue pages only, targeting 60 unique books. It will not scrape the entire catalogue.

### Data collected
- Book title
- Product URL
- Price
- Availability
- Rating
- Description
- Source catalogue page
- Fetch timestamp

### Robots.txt check
The URL https://books.toscrape.com/robots.txt returned HTTP 404 Not Found. No robots file was found.

### Responsible scraping
I will use an identifying User-Agent, set request timeouts, wait at least 500 milliseconds between real requests, and cache downloaded pages during development.

I will not reuse this code on another site without checking its rules and terms first.
