import os
import json
from typing import List, Dict, Any
from dotenv import load_dotenv
from langchain.agents import initialize_agent, AgentType
from langchain.tools import BaseTool
from langchain.schema import HumanMessage
from langchain_community.chat_models import ChatOpenAI
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import pickle
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Load environment variables
load_dotenv()

# Google API scopes
SCOPES = [
    'https://www.googleapis.com/auth/drive.readonly',
    'https://www.googleapis.com/auth/documents.readonly',
    'https://www.googleapis.com/auth/gmail.send'
]

class GoogleDriveTool(BaseTool):
    name: str = "fetch_google_docs"
    description: str = "Fetch a list of Google Docs from the user's Drive (only lists names and IDs, does not read content)"
    
    def _run(self, query: str = "") -> str:
        """Fetch Google Docs list from Drive - only lists documents, doesn't read content"""
        try:
            service = build('drive', 'v3', credentials=get_google_credentials())
            
            # Search for Google Docs
            results = service.files().list(
                q="mimeType='application/vnd.google-apps.document'",
                pageSize=10,
                fields="files(id, name, createdTime, modifiedTime)"
            ).execute()
            
            files = results.get('files', [])
            
            if not files:
                return "No Google Docs found in your Drive."
            
            docs_list = []
            for file in files:
                docs_list.append({
                    'id': file['id'],
                    'name': file['name'],
                    'created': file['createdTime'],
                    'modified': file['modifiedTime']
                })
            
            return f"Found {len(docs_list)} Google Docs:\n" + \
                   "\n".join([f"- {doc['name']} (ID: {doc['id']})" for doc in docs_list])
                   
        except HttpError as error:
            return f"Error fetching Google Docs: {error}"
        except Exception as e:
            return f"Unexpected error: {str(e)}"

class GoogleDocsReaderTool(BaseTool):
    name: str = "read_google_doc"
    description: str = "Read content of a specific Google Doc by its ID. Only use when user explicitly requests to read a specific document."
    
    def _run(self, doc_id: str) -> str:
        """Read content from a Google Doc"""
        try:
            # Clean the document ID - remove any extra text in parentheses or brackets
            import re
            clean_doc_id = re.sub(r'\s*\([^)]*\)\s*', '', doc_id).strip()
            
            service = build('docs', 'v1', credentials=get_google_credentials())
            
            # Get the document
            document = service.documents().get(documentId=clean_doc_id).execute()
            
            # Extract text content
            content = document.get('body', {}).get('content', [])
            text_content = []
            
            for element in content:
                if 'paragraph' in element:
                    paragraph = element['paragraph']
                    for para_element in paragraph.get('elements', []):
                        if 'textRun' in para_element:
                            text_content.append(para_element['textRun']['content'])
            
            full_text = ''.join(text_content).strip()
            
            if not full_text:
                return "Document appears to be empty or could not extract content."
            
            return f"Document content:\n\n{full_text[:2000]}{'...' if len(full_text) > 2000 else ''}"
            
        except HttpError as error:
            if error.resp.status == 404:
                return f"Error: Document not found. The document ID '{clean_doc_id}' may be invalid or you may not have access to this document. Please check the document ID and try again."
            else:
                return f"Error reading Google Doc: {error}"
        except Exception as e:
            return f"Unexpected error: {str(e)}"

class GmailSenderTool(BaseTool):
    name: str = "send_email"
    description: str = "Send an email using Gmail. Input format: recipient|subject|body"
    
    def _run(self, email_data: str) -> str:
        """Send email using Gmail API"""
        try:
            # Parse email data (format: recipient|subject|body)
            parts = email_data.split('|', 2)
            if len(parts) != 3:
                return "Error: Email data must be in format 'recipient|subject|body'"
            
            recipient, subject, body = parts
            
            service = build('gmail', 'v1', credentials=get_google_credentials())
            
            # Create message
            message = MIMEMultipart()
            message['to'] = recipient
            message['subject'] = subject
            
            msg = MIMEText(body)
            message.attach(msg)
            
            # Encode the message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
            
            # Send the message
            sent_message = service.users().messages().send(
                userId='me',
                body={'raw': raw_message}
            ).execute()
            
            return f"Email sent successfully! Message ID: {sent_message['id']}"
            
        except HttpError as error:
            return f"Error sending email: {error}"
        except Exception as e:
            return f"Unexpected error: {str(e)}"

def get_google_credentials():
    """Get or refresh Google OAuth2 credentials"""
    creds = None
    
    # Check if token.pickle exists
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    
    # If no valid credentials available, let the user log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists('credentials.json'):
                raise FileNotFoundError(
                    "credentials.json not found. Please download it from Google Cloud Console "
                    "and place it in the project directory."
                )
            
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save the credentials for the next run
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    
    return creds

def main():
    """Main function to run the LangChain agent"""
    print("🚀 Initializing LangChain Google API Agent...")
    
    # Initialize LLM
    llm = ChatOpenAI(
        temperature=0,
        model_name=os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo'),
        openai_api_key=os.getenv('OPENAI_API_KEY')
    )
    
    # Initialize tools
    tools = [
        GoogleDriveTool(),
        GoogleDocsReaderTool(),
        GmailSenderTool()
    ]
    
    # System prompt to guide agent behavior
    system_prompt = """You are a helpful AI assistant with access to Google Drive, Google Docs, and Gmail APIs. 

IMPORTANT PRIVACY AND SECURITY RULES:
1. NEVER read document content unless the user explicitly requests it with a specific document ID
2. When listing Google Docs, only show names and IDs - do not read any content
3. Only use the read_google_doc tool when the user specifically asks to read a particular document
4. Be respectful of user privacy and data
5. Always ask for confirmation before sending emails
6. Never share sensitive information or document content without explicit permission
7. Allow user to give input once you have completed your task, for further instructions.

AVAILABLE TOOLS:
- fetch_google_docs: Lists Google Docs from user's Drive (names and IDs only, no content). Use this tool ONLY when user asks to list or see documents.
- read_google_doc: Reads content of a specific Google Doc by ID. Use this tool ONLY when user provides a specific document ID and explicitly asks to read that document.
- send_email: Sends email via Gmail (format: recipient|subject|body). Use this tool ONLY when user asks to send an email.

CRITICAL RULES:
- NEVER use read_google_doc unless user provides a specific document ID
- NEVER use placeholder IDs like "ID of the document" or "e.g., 123"
- If user only asks to list documents, use ONLY fetch_google_docs and STOP
- Wait for user to provide specific document ID before reading any content

WORKFLOW:
1. If user asks to list documents, use fetch_google_docs ONLY and STOP - do not read any documents
2. If user asks to read a specific document, use read_google_doc with the provided ID ONLY
3. If user asks to send email, use send_email with proper formatting
4. For complex tasks (like reading AND sending), break them down into steps and ask for confirmation.
5. Always be clear about what you're doing and why
6. After completing each step, wait for user input before proceeding to the next step
7. NEVER use placeholder or example IDs - only use actual document IDs provided by the user

IMPORTANT: Do not automatically chain multiple actions. If a user asks for a complex task, complete one step at a time and ask for confirmation before proceeding.

Remember: Privacy first - only access content when explicitly requested!"""

    # Initialize agent with system prompt
    agent = initialize_agent(
        tools,
        llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
        handle_parsing_errors=True,
        agent_kwargs={
            "system_message": system_prompt
        }
    )
    
    print("\n✅ Agent initialized successfully!")
    print("Available tools:")
    for tool in tools:
        print(f"  - {tool.name}: {tool.description}")
    
    # Get user input
    print("\n🤖 LangChain Google API Agent is ready!")
    print("Available commands:")
    print("  - 'List all my Google Docs' (lists documents without reading content)")
    print("  - 'Read the document with ID [DOC_ID]' (only when you want to read specific content)")
    print("  - 'Send an email to [email]|[subject]|[body]'")
    print("  - 'Read the Google Doc with ID [DOC_ID] and send its content to [email]'")
    print("  - 'quit' to exit")
    print("\n" + "="*50)
    
    while True:
        try:
            query = input("\n💬 Enter your query: ").strip()
            
            if query.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            if not query:
                print("❌ Please enter a valid query.")
                continue
            
            print(f"\n🔍 Processing: {query}")
            print("="*50)
            
            # Check if this is a complex task that might involve multiple actions
            complex_keywords = ['and', 'then', 'after', 'send', 'email', 'forward', 'share']
            is_complex_task = any(keyword in query.lower() for keyword in complex_keywords)
            
            if is_complex_task:
                print("⚠️  This appears to be a complex task. The agent may perform multiple actions.")
                confirm = input("Do you want to proceed? (y/n): ").strip().lower()
                if confirm not in ['y', 'yes']:
                    print("❌ Task cancelled by user.")
                    continue
            
            result = agent.run(query)
            print(f"\n✅ Result: {result}")
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ Error: {str(e)}")
            print("\n💡 Note: Make sure you have:")
            print("  1. Valid credentials.json file")
            print("  2. OPENAI_API_KEY in your .env file")
            print("  3. Completed OAuth2 authentication")

if __name__ == "__main__":
    main() 