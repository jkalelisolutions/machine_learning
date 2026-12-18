# WEEKLY SALES GENERATOR

This is a weekly email generator that reads csv files one by one everyday, calculate the total, merges them, and then send a weekly report through email with an AI generated comment on how you have perfomed through out the week. This tool is great for businesses which use a lot of time going through sales and producing reports. It saves upto 45 min of your time.

## How to Setup

1. Install Python 3 on Windows and make sure the Python launcher (`py`) is available.
2. Open Command Prompt in this folder and install the required packages:

   ```text
   py -3 -m pip install schedule anthropic python-dotenv
   ```

3. Keep `config.env` beside `GENERATOR.bat` and `Day24_exercise.py`. Add these settings:

   ```text
   EMAIL_ADDRESS=youremail@gmail.com
   EMAIL_APP=your_gmail_app_password
   ANTHROPIC_API=your_anthropic_api_key
   ```

   `config.env` is read by the Python script; do not run it as a command or share it. Create a Gmail app password under Google Account security / 2-Step Verification / App passwords. Get the Anthropic key from <https://platform.claude.com/keys/api-keys>.

### How to Run

Double-click `GENERATOR.bat`. It creates `%USERPROFILE%\Documents\Sales` if needed and keeps the command window open while the scheduler runs. Keep the window open; the app checks for scheduled jobs every 30 seconds. The logs are in `Sales.log` inside the `Sales` folder. Press Ctrl+C to stop the generator.

The script expects incoming CSV files in that `Sales` folder. It processes new CSVs daily at 18:00, merges CSVs on Friday at 18:00, and sends the report on Saturday at 18:00. The computer must be on and the generator running at those times.

I would charge KES 25000 to setup this tool.
