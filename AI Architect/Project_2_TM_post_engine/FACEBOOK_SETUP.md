# Facebook API Setup Guide

This guide will help you set up Facebook API credentials to enable automatic posting to your Toastmasters club's Facebook Page.

## Prerequisites

- A Facebook account with admin access to your Toastmasters club's Facebook Page
- Access to [Facebook Developers](https://developers.facebook.com/)

## Step-by-Step Setup

### Step 1: Create a Facebook App

1. Go to [Facebook Developers](https://developers.facebook.com/)
2. Click "My Apps" → "Create App"
3. Select "Business" as the app type
4. Fill in:
   - **App Name**: e.g., "Toastmaster Monthly Post"
   - **App Contact Email**: Your email address
5. Click "Create App"

### Step 2: Get Your Page ID

Your Page ID can be found in your Facebook Page URL:
- If your URL is: `https://www.facebook.com/profile.php?id=100086415228602`
- Your Page ID is: `100086415228602`

Alternatively:
1. Go to your Facebook Page
2. Click "About" → Scroll down to find "Page ID"

### Step 3: Add Facebook Login Product

1. In your Facebook App dashboard, click "Add Product"
2. Find "Facebook Login" and click "Set Up"
3. Select "Web" as the platform
4. Add your site URL (can be `http://localhost:8000` for local development)
5. Click "Save"

### Step 4: Configure Permissions

1. Go to "Facebook Login" → "Settings"
2. Add "Valid OAuth Redirect URIs":
   - `http://localhost:8000` (for local development)
   - Your production URL (if applicable)
3. Click "Save Changes"

### Step 5: Generate User Access Token

1. Go to [Graph API Explorer](https://developers.facebook.com/tools/explorer/)
2. Select your app from the "Meta App" dropdown
3. Click "Generate Access Token"
4. Select the following permissions:
   - `pages_show_list` - Lists pages you manage
   - `pages_read_engagement` - Read engagement metrics
   - `pages_manage_posts` - **Required** - Allows posting to pages
5. Click "Generate Access Token"
6. Copy the generated token (this is a short-lived token, expires in 1-2 hours)

### Step 6: Exchange for Long-Lived Token

Short-lived tokens expire quickly. Exchange it for a long-lived token:

**Using Graph API Explorer:**
1. In Graph API Explorer, change the endpoint to:
   ```
   /oauth/access_token
   ```
2. Add these parameters:
   - `grant_type`: `fb_exchange_token`
   - `client_id`: Your App ID (found in App Settings)
   - `client_secret`: Your App Secret (found in App Settings → Basic)
   - `fb_exchange_token`: Your short-lived token from Step 5
3. Click "Submit"
4. Copy the `access_token` from the response (this is your long-lived user token)

### Step 7: Get Page Access Token

1. In Graph API Explorer, change the endpoint to:
   ```
   /{page-id}?fields=access_token
   ```
   Replace `{page-id}` with your Page ID (e.g., `100086415228602`)
2. Use your long-lived user token as the access token
3. Click "Submit"
4. Copy the `access_token` from the response (this is your **Page Access Token**)

### Step 8: Add Credentials to .env File

Create a `.env` file in your project root (or update existing one):

```env
FACEBOOK_PAGE_ACCESS_TOKEN=your_page_access_token_here
FACEBOOK_PAGE_ID=100086415228602
```

**Important**: 
- Use the **Page Access Token** from Step 7, not the User Access Token
- Never commit your `.env` file to version control
- Page Access Tokens don't expire (unless revoked)

## Verifying Your Setup

1. Start your application: `python main.py`
2. Generate a post using the web interface
3. Click "Approve & Post to Facebook" on a Facebook post
4. Check your Facebook Page to verify the post was scheduled

## Troubleshooting

### Error: "Facebook API credentials not configured"
- Make sure your `.env` file exists and contains both `FACEBOOK_PAGE_ACCESS_TOKEN` and `FACEBOOK_PAGE_ID`
- Restart your application after adding credentials

### Error: "Invalid OAuth access token"
- Your token may have expired or been revoked
- Generate a new Page Access Token following Steps 5-7

### Error: "Insufficient permissions"
- Make sure you requested `pages_manage_posts` permission
- Verify you're using a Page Access Token, not a User Access Token

### Error: "Scheduled time must be at least 10 minutes in the future"
- Facebook requires posts to be scheduled at least 10 minutes ahead
- The application automatically handles this validation

## Security Notes

- **Never share your access tokens** publicly
- **Never commit tokens** to version control
- Page Access Tokens are long-lived but can be revoked from Facebook Page Settings → Page Roles
- If your token is compromised, revoke it immediately and generate a new one

## Additional Resources

- [Facebook Graph API Documentation](https://developers.facebook.com/docs/graph-api)
- [Page Access Tokens Guide](https://developers.facebook.com/docs/pages/access-tokens)
- [Facebook Permissions Reference](https://developers.facebook.com/docs/permissions/reference)


