# Agentic Test

This project serves as a testing ground and demonstration for implementing and utilizing Agentic AI capabilities. It aims to showcase how an AI agent can interact with external tools and services, such as Google Sheets via Apps Script, to achieve specific tasks.

# Google Sheet Search with Gemini

This project provides an interface to search a specified Google Spreadsheet using the Google Gemini API, leveraging a Google Apps Script API Executable for spreadsheet interaction.

## Setup

To get this project running, you'll need to configure several environment variables. Create a `.env` file in the root of your project (similar to the `.env.example` provided) and populate it with the following:

1.  **`GEMINI_API_KEY`**:
    *   Obtain your API key from Google AI Studio or Google Cloud Console.

2.  **`SCRIPT_ID`**:
    *   This is the ID of your deployed Google Apps Script API Executable. You'll find it after deploying your Apps Script project as an API Executable.

3.  **`SPREADSHEET_ID`**:
    *   The ID of the Google Spreadsheet you intend to search. This can be found in the URL of your Google Sheet (e.g., `https://docs.google.com/spreadsheets/d/YOUR_SPREADSHEET_ID/edit`).

4.  **`GOOGLE_OAUTH_CLIENT_ID`** & **`GOOGLE_OAUTH_CLIENT_SECRET`**:
    *   Your OAuth 2.0 Client ID and Client Secret from Google Cloud Console.
    *   For this project, ensure you create an "OAuth client ID" of type **"Desktop app"** in Google Cloud Console under "APIs & Services" > "Credentials".

5.  **`ACCESS_TOKEN`**:
    *   An OAuth 2.0 Access Token required for calling the Google Apps Script Execution API.
    *   This token is typically short-lived and needs to be refreshed.
    *   **Important**: Ensure the token has the necessary scopes:
        *   `https://www.googleapis.com/auth/script.external_request`
        *   `https://www.googleapis.com/auth/spreadsheets.readonly`
        *   `https://www.googleapis.com/auth/drive.readonly` (often useful)
        *   `offline` (to obtain a refresh token)

## Obtaining the Access Token (Session Token)

The `getSessionToken.py` script is intended to help automate the OAuth 2.0 flow for desktop applications to retrieve an access token.

**Important Message:**
At this moment, `getSessionToken.py` is **not fully functional** for automatic token acquisition and `.env` file update.

**Current Workaround:**
We recommend using a tool like [Postman](https://www.postman.com/) or Google's [OAuth 2.0 Playground](https://developers.google.com/oauthplayground/) to manually obtain your `ACCESS_TOKEN` (and `REFRESH_TOKEN` if desired) and then manually update the `ACCESS_TOKEN` variable in your `.env` file.

**Steps to manually obtain an Access Token (e.g., using Postman):**
1.  In Postman, create a new request.
2.  Go to the "Authorization" tab.
3.  Select "OAuth 2.0" as the Type.
4.  Configure as follows:
    *   **Grant Type**: Authorization Code
    *   **Callback URL**: `http://localhost` (or `urn:ietf:wg:oauth:2.0:oob`) - *Must match what's configured in your Google Cloud Console OAuth Client ID for "Desktop app".*
    *   **Auth URL**: `https://accounts.google.com/o/oauth2/auth`
    *   **Access Token URL**: `https://oauth2.googleapis.com/token`
    *   **Client ID**: Your `GOOGLE_OAUTH_CLIENT_ID` from your `.env`
    *   **Client Secret**: Your `GOOGLE_OAUTH_CLIENT_SECRET` from your `.env`
    *   **Scope**: `https://www.googleapis.com/auth/script.external_request https://www.googleapis.com/auth/spreadsheets.readonly https://www.googleapis.com/auth/drive.readonly offline`
    *   **Client Authentication**: Send client credentials in body
5.  Click "Get New Access Token". This will open a browser window for you to authenticate with Google and grant permissions.
6.  Once authorized, Postman will return the `access_token` and `refresh_token`.
7.  Copy the `access_token` and paste it into the `ACCESS_TOKEN` variable in your project's `.env` file. If you also obtained a `REFRESH_TOKEN`, you can store it in the `.env` file as well (uncommenting the `REFRESH_TOKEN` line).

## Usage

(Further instructions on how to run the application and perform searches would go here, once the main application logic is defined.)