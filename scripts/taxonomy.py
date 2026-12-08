"""Keyword-based classification (no LLM, zero token cost).

Categories are functional domains; collections are curated cross-category sets.
First rule that scores highest wins; ties resolved by rule order.
"""

CATEGORIES = [
    ("databases", "Databases", [
        "database", "postgres", "postgresql", "sql", "mysql", "mariadb", "sqlite", "mongodb",
        "redis", "clickhouse", "snowflake", "bigquery", "duckdb", "supabase", "neon", "planetscale",
        "qdrant", "pinecone", "weaviate", "chroma", "vector database", "nosql", "dynamodb", "cassandra",
        "elasticsearch", "opensearch", "cockroach", "timescale",
    ]),
    ("web-search", "Web Search & Research", [
        "web search", "search engine", "serp", "google search", "brave search", "tavily", "exa ",
        "perplexity", "searxng", "duckduckgo", "news search", "search the web", "keyword research",
    ]),
    ("browser-automation", "Browser & Scraping", [
        "browser", "playwright", "puppeteer", "selenium", "scraping", "scraper", "crawler", "crawl",
        "screenshot", "chrome", "firefox", "headless", "web automation", "scrape",
    ]),
    ("dev-tools", "Developer Tools", [
        "github", "gitlab", "git ", "repository", "codebase", "ide", "terminal", "shell", "bash",
        "npm", "package manager", "pypi", "ci/cd", "pipeline", "jira", "linear", "sentry", "vercel",
        "netlify", "deploy", "docker", "kubernetes", "helm", "terraform", "ansible", "devops",
        "cloudflare", "aws", "azure", "gcp", "google cloud", "pull request", "issue tracker", "stack trace",
        "code review", "lint", "debugger", "build system", "mcp server", "toolchain", "monorepo",
    ]),
    ("design", "Design & Creative", [
        "figma", "design", "canva", "sketch", "ui/ux", "wireframe", "prototype", "icon", "font",
        "typography", "color palette", "logo", "illustration", "photoshop", "blender", "3d model",
    ]),
    ("ai-models", "AI Models & Agents", [
        "llm", "large language model", "openai", "anthropic", "claude", "gemini", "ollama",
        "inference", "hugging face", "huggingface", "embedding", "openrouter", "groq", "replicate",
        "model context", "agent", "prompt", "fine-tun", "llm gateway", "token count", "rag pipeline",
        "ai model", "speech to text", "transcription",
    ]),
    ("finance", "Finance & Trading", [
        "stock", "trading", "crypto", "bitcoin", "ethereum", "defi", "forex", "market data",
        "portfolio", "bank", "payment", "invoice", "billing", "accounting", "tax", "payroll",
        "quickbooks", "stripe", "plaid", "financial", "sec filing", "earnings", "exchange rate",
    ]),
    ("productivity", "Productivity & Work", [
        "notion", "todo", "to-do", "task management", "calendar", "email", "gmail", "outlook",
        "slack", "discord", "telegram", "whatsapp", "sms", "meeting", "zoom", "teams", "drive",
        "google docs", "google sheets", "spreadsheet", "wiki", "note", "reminder", "crm", "asana",
        "trello", "clickup", "monday.com", "airtable", "workspace", "confluence", "obsidian",
    ]),
    ("data-analytics", "Data & Analytics", [
        "analytics", "dashboard", "metrics", "statistics", "data analysis", "dataset", "csv",
        "data pipeline", "etl", "monitoring", "observability", "logging", "grafana", "prometheus",
        "business intelligence", "data warehouse", "chart", "visualization",
    ]),
    ("security", "Security & Compliance", [
        "security", "vulnerability", "cve", "pentest", "penetration", "threat", "malware", "compliance",
        "audit", "snyk", "secrets", "encryption", "soc 2", "gdpr", "firewall", "zero trust", "osint",
    ]),
    ("ecommerce", "Commerce & Retail", [
        "shopify", "ecommerce", "e-commerce", "online store", "product listing", "order management",
        "woocommerce", "amazon", "etsy", "marketplace", "shopping", "price comparison", "retail",
        "inventory", "checkout", "dropship",
    ]),
    ("maps-travel", "Maps, Travel & Weather", [
        "map", "geocod", "location", "places", "travel", "flight", "hotel", "booking", "weather",
        "transit", "route", "directions", "logistics", "shipping", "address", "gis", "geo ",
    ]),
    ("media", "Media & Content", [
        "video", "audio", "music", "podcast", "youtube", "tiktok", "instagram", "photo", "image",
        "spotify", "soundcloud", "streaming", "subtitle", "caption", "media library", "screenshot",
        "gif", "avatar", "thumbnail",
    ]),
    ("docs-knowledge", "Docs & Knowledge", [
        "documentation", "docs search", "knowledge base", "knowledge graph", "pdf", "memory",
        "reference", "documentation search", "api reference", "manual", "handbook", "changelog",
        "readme", "knowledge", "semantic search", "document search",
    ]),
    ("marketing-seo", "Marketing & SEO", [
        "seo", "marketing", "advertising", "ads ", "campaign", "lead generation", "social media",
        "brand", "content marketing", "backlink", "analytics for", "growth", "email marketing",
        "newsletter", "reddit", "influencer",
    ]),
    ("health-science", "Health & Science", [
        "health", "medical", "clinical", "patient", "bio", "genom", "pubmed", "arxiv", "scientific",
        "research paper", "chemistry", "physics", "drug", "fda", "nutrition", "fitness",
    ]),
    ("legal-gov", "Legal & Government", [
        "law", "legal", "legislation", "bill", "court", "patent", "government", "public data",
        "regulation", "tax office", "municipal", "policy", "open data",
    ]),
    ("education", "Education & Learning", [
        "learning", "course", "tutor", "school", "university", "education", "study", "flashcard",
        "quiz", "student",
    ]),
    ("files-storage", "Files & Storage", [
        "file system", "filesystem", "file storage", "s3", "object storage", "dropbox", "onedrive",
        "upload", "backup", "archive", "file conversion", "document conversion", "ocr",
    ]),
    ("language", "Language & Translation", [
        "translat", "language", "localization", "grammar", "dictionary", "multilingual", "hangul",
    ]),
]

# Curated collections: cross-category slices with a hand-written intro.
COLLECTIONS = [
    {
        "slug": "korea-data",
        "title": "Korea Data & Services",
        "tagline": "Korean public data, law, finance, real estate and commerce, served to AI agents.",
        "intro": "Korea is one of the thinnest slices in the MCP ecosystem: most registries index only a "
                 "handful of servers that read Korean sources. Every server below was measured by our "
                 "probe, so you can see which Korean endpoints actually answer before you wire one into "
                 "an agent. Coverage clusters around public data (data.go.kr), law and legislation, "
                 "stock filings (DART), real estate transactions and e-commerce catalogues.",
        "match": ["korea", "korean", "한국", "kosis", "data.go.kr", "dart", "kr-"],
        "min": 5,
    },
    {
        "slug": "hosted-databases",
        "title": "Hosted Database Access",
        "tagline": "Query Postgres, SQLite, Mongo, ClickHouse and warehouses straight from an agent.",
        "intro": "The database slice is the most contested part of the registry, so the differentiator is "
                 "not existence but readiness: which endpoints require an API key, which answer in under "
                 "200 ms, and which have gone dark since their last release. Filter by live status before "
                 "you install anything.",
        "category": "databases",
        "min": 8,
    },
    {
        "slug": "no-auth-remote",
        "title": "Remote Servers With No Key Required",
        "tagline": "Endpoints that answered our probe without authentication.",
        "intro": "Most remote MCP servers sit behind an API key or an OAuth handshake, which makes a quick "
                 "evaluation impossible. This collection holds only servers whose endpoint returned a "
                 "normal response to an unauthenticated probe in the latest weekly run, plus their "
                 "measured latency. Good for a five-minute test drive.",
        "special": "no_auth",
        "min": 8,
    },
    {
        "slug": "developer-workflow",
        "title": "Developer Workflow",
        "tagline": "Repos, issues, reviews, deploys and logs inside the agent.",
        "intro": "The most practical MCP servers are the ones that let an agent read the state of your "
                 "engineering system instead of guessing: repository metadata, pull requests, CI results, "
                 "issue trackers, deploy logs and error trackers.",
        "category": "dev-tools",
        "min": 8,
    },
    {
        "slug": "web-research",
        "title": "Web Research & Search",
        "tagline": "Search, fetch and read the open web from inside a model.",
        "intro": "Search is the single most requested tool in agent builds. The servers here either "
                 "front a commercial search API or drive a real browser; the probe latency tells you "
                 "which ones will make a chat turn feel slow.",
        "category": "web-search",
        "min": 6,
    },
    {
        "slug": "ai-agent-building",
        "title": "AI Model & Agent Building Blocks",
        "tagline": "Model routing, embeddings, prompts and agent plumbing.",
        "intro": "Servers that expose model catalogues, inference endpoints, embedding stores or agent "
                 "orchestration to another agent. Useful when you are building a second layer on top of "
                 "a provider rather than calling it directly.",
        "category": "ai-models",
        "min": 8,
    },
    {
        "slug": "finance-trading",
        "title": "Finance & Trading Data",
        "tagline": "Prices, filings, payments and market data for agents.",
        "intro": "Finance servers are where authentication is most common and where a dead endpoint is "
                 "most expensive. Each entry shows its last probe result and whether a key is required "
                 "before you build a strategy or a bookkeeping flow around it.",
        "category": "finance",
        "min": 8,
    },
    {
        "slug": "productivity-suite",
        "title": "Work & Productivity Suites",
        "tagline": "Notion, Slack, calendars, mail and task boards.",
        "intro": "Turning a chat model into an assistant that can actually file, message and schedule. "
                 "Almost every server in this slice uses OAuth, so the probe result reads AUTH_REQUIRED "
                 "even when the server is perfectly healthy.",
        "category": "productivity",
        "min": 8,
    },
    {
        "slug": "design-media",
        "title": "Design & Media Generation",
        "tagline": "Figma files, images, video and audio in agent workflows.",
        "intro": "Creative tooling arrived late to MCP and is still the least uniform: some servers read a "
                 "design file, others generate media. Check transport and auth before assuming a hosted "
                 "endpoint will work inside a desktop client that only speaks stdio.",
        "category": "design",
        "min": 5,
    },
    {
        "slug": "korea-public-data",
        "title": "Korea Public Data for Agents",
        "tagline": "data.go.kr, statistics, transit and local commerce.",
        "intro": "A narrow slice of the Korea collection: servers that read government or public "
                 "institution data. They are the ones most useful for Korean-language assistants, and "
                 "the ones least likely to appear in an English-language directory.",
        "match": ["korea", "korean", "data.go.kr", "kosis", "공공데이터", "transit", "tago"],
        "min": 4,
    },
]

STOPWORDS = set("""a an the and or of for to with in on at by from as is are be this that it its your you
our we their they can will via into without using use used than then more most other others""".split())
