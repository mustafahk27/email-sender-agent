# LangChain Google API Agent

A small, working LangChain agent that integrates with Google APIs for document management and email functionality.

## Features

✅ **Three Custom Tools:**
1. **Google Drive Tool** - Fetch list of Google Docs from user's Drive
2. **Google Docs Reader Tool** - Read content of a specific Google Doc by ID
3. **Gmail Sender Tool** - Send emails using Gmail API

✅ **Google API Integration:**
- Google Drive API (list docs)
- Google Docs API (read doc content)
- Gmail API (send email)

✅ **OAuth2 Authentication** - Secure Google API access
✅ **LangChain Agent** - Uses ZERO_SHOT_REACT_DESCRIPTION agent type
✅ **CLI-based** - Simple command-line interface

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable these APIs:
   - Google Drive API
   - Google Docs API
   - Gmail API

### 3. Create OAuth2 Credentials

1. In Google Cloud Console, go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth 2.0 Client IDs"
3. Choose "Desktop application"
4. Download the `credentials.json` file
5. Place `credentials.json` in the project directory

### 4. Set Environment Variables

Copy `env.example` to `.env` and add your OpenAI API key:

```bash
cp env.example .env
```

Edit `.env`:
```
OPENAI_API_KEY=your_actual_openai_api_key_here
OPENAI_MODEL=gpt-3.5-turbo
```

### 5. First Run Authentication

On first run, the script will:
1. Open a browser window for Google OAuth2 authentication
2. Ask you to authorize the application
3. Save credentials to `token.pickle` for future use

## Usage

### Run the Agent

```bash
python main.py
```

The agent will:
1. Initialize with all three tools
2. Run a test command: "Read the Google Doc with ID X and send its content to abc@example.com"
3. Demonstrate the full workflow

### Custom Queries

You can modify the test query in `main.py` or create your own agent instance:

```python
# Example custom queries
agent.run("List all my Google Docs")
agent.run("Read the document with ID 1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms")
agent.run("Send an email to john@example.com|Test Subject|Hello from LangChain!")
```

## Tool Descriptions

### 1. fetch_google_docs
- **Purpose**: Lists all Google Docs in your Drive
- **Input**: Optional query string
- **Output**: Formatted list of documents with IDs

### 2. read_google_doc
- **Purpose**: Reads content from a specific Google Doc
- **Input**: Document ID (string)
- **Output**: Document content (truncated to 2000 chars)

### 3. send_email
- **Purpose**: Sends email via Gmail API
- **Input**: "recipient|subject|body" (pipe-separated)
- **Output**: Confirmation message with message ID

## File Structure

```
email-sender-agent/
├── main.py              # Main agent implementation
├── requirements.txt     # Python dependencies
├── env.example         # Environment variables template
├── README.md           # This file
├── credentials.json    # Google OAuth2 credentials (you provide)
└── token.pickle        # Cached OAuth2 tokens (auto-generated)
```

## Troubleshooting

### Common Issues

1. **"credentials.json not found"**
   - Download credentials.json from Google Cloud Console
   - Place it in the project directory

2. **"OPENAI_API_KEY not set"**
   - Add your OpenAI API key to `.env` file
   - Ensure the file is named `.env` (not `env.example`)

3. **OAuth2 Authentication Errors**
   - Delete `token.pickle` and re-run
   - Ensure your Google Cloud project has the required APIs enabled

4. **Permission Errors**
   - Check that your Google account has access to the documents
   - Verify Gmail API is enabled in Google Cloud Console

### API Limits

- Google Drive API: 1000 requests per 100 seconds per user
- Google Docs API: 300 requests per minute per user
- Gmail API: 250 requests per user per second

## Security Notes

- Never commit `credentials.json` or `token.pickle` to version control
- Add them to `.gitignore` if using git
- Keep your OpenAI API key secure

## Dependencies

- **langchain**: Core agent framework
- **langchain-openai**: OpenAI integration
- **google-api-python-client**: Google APIs client
- **google-auth**: Google authentication
- **python-dotenv**: Environment variable management

## License

This project is for educational and demonstration purposes. 