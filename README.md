# Shopify Insights Fetcher

A Python application that extracts insights from Shopify stores without using the official API.

## Features

- **Product Catalog Extraction**: Get complete product lists with details
- **Store Information**: Brand name, description, logo, and policies
- **FAQ Extraction**: Automatically extract and structure FAQs
- **Contact Information**: Emails, phone numbers, and addresses
- **Social Media**: Instagram, Facebook, Twitter, and other handles
- **Competitor Analysis**: Find and analyze competitor brands
- **Database Storage**: MySQL persistence for all scraped data
- **RESTful API**: Clean API endpoints with documentation

## Tech Stack

- **Backend**: FastAPI (Python)
- **Database**: MySQL with SQLAlchemy ORM
- **Web Scraping**: BeautifulSoup4, Selenium
- **AI Integration**: OpenAI GPT for data structuring
- **API Docs**: Auto-generated Swagger UI
- **Testing**: Built-in test suite

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd shopify-insights
```

2. Run the setup script:
```bash
python setup.py
```

3. Update the `.env` file with your credentials:
```env
DATABASE_URL=mysql://username:password@localhost:3306/shopify_insights
OPENAI_API_KEY=your_api_key_here
```

4. Start the application:
```bash
python run.py
```

5. Open your browser and visit: http://localhost:8000/docs

## Usage

### Fetch Store Insights

```bash
curl -X POST "http://localhost:8000/api/v1/insights/fetch" \
     -H "Content-Type: application/json" \
     -d '{"website_url": "https://memy.co.in"}'
```

### Analyze Competitors

```bash
curl -X POST "http://localhost:8000/api/v1/competitors/analyze" \
     -H "Content-Type: application/json" \
     -d '{"website_url": "https://memy.co.in", "max_competitors": 5}'
```

### Get Stored Insights

```bash
curl "http://localhost:8000/api/v1/insights/1"
```

## API Endpoints

- `POST /api/v1/insights/fetch` - Fetch insights from a store
- `GET /api/v1/insights/{id}` - Get stored insights
- `POST /api/v1/competitors/analyze` - Analyze competitors
- `GET /api/v1/competitors/{id}` - Get competitor analysis
- `GET /api/v1/stores` - List all stores
- `GET /docs` - Interactive API documentation

## Project Structure

```
shopify-insights/
├── app/
│   ├── config.py          # Configuration settings
│   ├── main.py            # FastAPI application
│   ├── models/            # Database models and schemas
│   ├── database/          # Database connection and migrations
│   ├── services/          # Business logic services
│   └── utils/             # Helper utilities
├── requirements.txt        # Python dependencies
├── run.py                 # Application runner
├── setup.py               # Setup script
└── test_app.py            # Test suite
```

## Configuration

The application uses environment variables for configuration. Key settings:

- `DATABASE_URL`: MySQL connection string
- `OPENAI_API_KEY`: OpenAI API key for AI features
- `DEBUG`: Enable debug mode
- `LOG_LEVEL`: Logging level

## Testing

Run the test suite:

```bash
python test_app.py
```

## Demo

Run the demo script to see project overview:

```bash
python demo.py
```

## Requirements

- Python 3.8+
- MySQL 5.7+
- Chrome/Chromium (for Selenium)

## License

This project is created for educational purposes.

## Author

Student Developer - GenAI Developer Intern Assignment
