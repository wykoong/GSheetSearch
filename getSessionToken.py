import os
import json
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from dotenv import load_dotenv # Import load_dotenv

def update_env_file(access_token: str, refresh_token: str | None = None):
    """
    Updates the .env file with the new ACCESS_TOKEN and optionally REFRESH_TOKEN.
    Preserves other environment variables and comments.
    """
    env_path = os.path.join(os.getcwd(), '.env')
    updated_lines = []
    access_token_updated = False
    refresh_token_updated = False

    if not os.path.exists(env_path):
        print(f"Warning: .env file not found at {env_path}. Creating a new one.")
        with open(env_path, 'w') as f:
            if access_token:
                f.write(f'ACCESS_TOKEN="{access_token}"\n')
            if refresh_token:
                f.write(f'REFRESH_TOKEN="{refresh_token}"\n')
        print("Created .env file with new tokens.")
        return

    with open(env_path, 'r') as f:
        lines = f.readlines()

    for line in lines:
        if line.strip().startswith('ACCESS_TOKEN='):
            updated_lines.append(f'ACCESS_TOKEN="{access_token}"\n')
            access_token_updated = True
        elif line.strip().startswith('REFRESH_TOKEN=') and refresh_token is not None:
            updated_lines.append(f'REFRESH_TOKEN="{refresh_token}"\n')
            refresh_token_updated = True
        else:
            updated_lines.append(line)

    # If ACCESS_TOKEN was not found, append it
    if not access_token_updated:
        if updated_lines and not updated_lines[-1].endswith('\n'): # Ensure last line has a newline
            updated_lines.append('\n')
        updated_lines.append(f'ACCESS_TOKEN="{access_token}"\n')
    
    # If REFRESH_TOKEN was not found and a new one exists, append it
    if not refresh_token_updated and refresh_token is not None:
        if updated_lines and not updated_lines[-1].endswith('\n'):
            updated_lines.append('\n')
        updated_lines.append(f'REFRESH_TOKEN="{refresh_token}"\n')

    with open(env_path, 'w') as f:
        f.writelines(updated_lines)
    
    print(f"\n.env file updated with new ACCESS_TOKEN.")
    if refresh_token is not None:
        print(f".env file updated with new REFRESH_TOKEN.")
    elif refresh_token_updated: # This implies it found an old refresh token but no new one, so it kept the old.
        print("Note: No new refresh token obtained, existing one (if any) in .env was preserved.")


def get_oauth_tokens(client_id: str, client_secret: str, scopes: list) -> tuple[str | None, str | None]:
    """
    Obtains an OAuth 2.0 access token (often referred to as a session token)
    and a refresh token using the Google 'installed application' flow.
    This process typically involves opening a web browser for the user to
    authenticate and authorize your application.

    Args:
        client_id: Your OAuth 2.0 Client ID from Google Cloud Console.
        client_secret: Your OAuth 2.0 Client Secret from Google Cloud Console.
        scopes: A list of API scopes required for your application
                (e.g., ["https://www.googleapis.com/auth/spreadsheets.readonly",
                        "https://www.googleapis.com/auth/script.external_request"]).

    Returns:
        A tuple containing (access_token: str, refresh_token: str) if successful.
        Returns (None, None) if the token acquisition fails.
        The refresh_token might be None if it's not the first authorization
        or if the 'offline' scope is not explicitly granted.

    Prerequisites:
    1.  **Google Cloud Project**: You need a Google Cloud Project with the
        necessary APIs enabled (e.g., Google Sheets API, Apps Script API).
    2.  **OAuth Client ID**: In the Google Cloud Console, navigate to
        "APIs & Services" > "Credentials". Create an "OAuth client ID".
        -   Select "Desktop app" as the application type for simplicity in this flow.
        -   If you choose "Web application", ensure "Authorized redirect URIs"
            include `http://localhost:<any_port>` (e.g., `http://localhost:8080`)
            and `urn:ietf:wg:oauth:2.0:oob`.
    3.  **Install Libraries**: `pip install google-auth google-auth-oauthlib python-dotenv`
    """
    # Construct the client configuration dictionary. This mimics the structure
    # of a `client_secrets.json` file.
    client_config = {
        "installed": { # Use "installed" for desktop/CLI apps
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["urn:ietf:wg:oauth:2.0:oob", "http://localhost"],
            "project_id": "your-google-cloud-project-id" # Optional but good practice
        }
    }

    # Initialize the InstalledAppFlow.
    flow = InstalledAppFlow.from_client_config(client_config, scopes)

    credentials = None
    try:
        # This function will open a browser window, prompt the user for
        # authentication and authorization, and then handle the redirection
        # and exchange of the authorization code for tokens.
        # `port=0` tells the system to pick a free port for the local server.
        credentials = flow.run_local_server(port=0)
    except Exception as e:
        print(f"An error occurred during the OAuth authorization flow: {e}")
        print("Please verify your Client ID and Client Secret, and ensure your")
        print("OAuth client in Google Cloud Console has correct 'Authorized redirect URIs'")
        print("configured (e.g., 'http://localhost' and/or 'urn:ietf:wg:oauth:2.0:oob').")
        return None, None

    if credentials and credentials.valid:
        access_token = credentials.token
        refresh_token = credentials.refresh_token
        return access_token, refresh_token
    else:
        print("Failed to obtain valid credentials.")
        return None, None

# Example usage (you would typically put this in your main script or a separate test):
if __name__ == '__main__':
    load_dotenv() # Load environment variables from .env file

    # !!! IMPORTANT !!! Replace these placeholders with your actual Client ID and Secret
    # obtained from the Google Cloud Console.
    YOUR_CLIENT_ID = os.getenv("GOOGLE_OAUTH_CLIENT_ID")
    YOUR_CLIENT_SECRET = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET")

    if not YOUR_CLIENT_ID or not YOUR_CLIENT_SECRET:
        print("Error: GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET must be set in your .env file.")
        exit(1)

    # Define the scopes required for your application.
    # These match the scopes mentioned in your .env file example.
    DESIRED_SCOPES = [
        "https://www.googleapis.com/auth/script.external_request",
        "https://www.googleapis.com/auth/spreadsheets.readonly",
        "https://www.googleapis.com/auth/drive.readonly", # Often useful for scripts
        "offline" # Request a refresh token for offline access
    ]

    print("Attempting to obtain OAuth tokens...")
    access_token, refresh_token = get_oauth_tokens(
        YOUR_CLIENT_ID,
        YOUR_CLIENT_SECRET,
        DESIRED_SCOPES
    )

    if access_token:
        print("\n--- Tokens Successfully Obtained ---")
        print(f"Access Token (Session Token): {access_token}")
        if refresh_token:
            print(f"Refresh Token: {refresh_token}")
            print("\nStore the refresh token securely. You can use it to get new access tokens without re-authenticating the user.")
        else:
            print("No Refresh Token obtained. This can happen if 'offline' scope was not included")
            print("or if you've previously authorized this application and still have valid credentials without needing a new refresh token.")
        
        # --- NEW: Update the .env file with the obtained tokens ---
        update_env_file(access_token, refresh_token)

    else:
        print("\n--- Failed to Obtain Tokens ---")
        print("Please review the error messages and your Google Cloud Console configuration.")
