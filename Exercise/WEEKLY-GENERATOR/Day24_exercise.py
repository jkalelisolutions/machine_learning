import os, csv,smtplib
import shutil
import logging
import schedule
import time
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart 
import anthropic
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().with_name("config.env"))
Source = Path(
    os.getenv("SALES_DATA_DIR", str(Path.home() / "Documents" / "Sales"))
).expanduser()
Source.mkdir(parents=True, exist_ok=True)
Log = Source / "Sales.log"
Processed_file = Source / "processed_sales.log"
client= anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API"))

logging.basicConfig(
    filename=Log,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8",
    force=True
)

def get_processed():
    if not Processed_file.exists():
        return set()
    return {
        line.strip()
        for line in Processed_file.read_text(encoding="utf-8").splitlines()
        if line.strip()

    }

def mark_processed(filename:str) -> None:
    with Processed_file.open("a", encoding="utf-8") as f:
        f.write(f"{filename}\n")

def process_file_daily():
    processed= get_processed()
    merged_output = Source / "Merged_Sales.csv"

    for path in sorted(Source.iterdir()):
        if not path.is_file() or path.suffix.lower() != ".csv" or path == merged_output:
            continue
        if path.name in processed:
            continue

        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames or not any(name and name.strip() for name in reader.fieldnames):
                logging.warning("Skipped sales file with no columns: %s", path.name)
                continue

        mark_processed(path.name)
        processed.add(path.name)
        logging.info("Processed new sales file: %s", path.name)



def merge_files(folder: Path) -> Path:
    output = folder / "Merged_Sales.csv"
    csv_paths = [
        path for path in folder.iterdir()
        if path.is_file()
        and path.suffix.lower() == ".csv"
        and path != output
    ]

    if not csv_paths:
        raise FileNotFoundError(f"No CSV files found in {folder}")

    fieldnames = None
    writer = None

    with output.open("w", encoding="utf-8-sig", newline="") as output_file:
        for source_path in csv_paths:
            with source_path.open(encoding="utf-8-sig", newline="") as input_file:
                reader = csv.DictReader(input_file)

                
                if not reader.fieldnames:
                    continue

                if writer is None:
                    fieldnames = reader.fieldnames
                    writer = csv.DictWriter(output_file, fieldnames=fieldnames)
                    writer.writeheader()
                    
                    
                elif reader.fieldnames != fieldnames:
                    raise ValueError(f"{source_path} has different columns.")
                rows = list(reader)
                writer.writerows(rows)

                   

        if writer is None:
            raise ValueError(f"No CSV files with headers found in {folder}")

    return output
    
    
        
    
                
def send_email(summary):
    get_processed()
    email=  merge_files(summary)
    sales= [] 
    if email is None:
        return {"No data found."}
    with open(email,"r", encoding="utf-8-sig", newline="")as f:
            data= list(csv.DictReader(f))
    for row in data:
            name= row["Name"].strip().lower()
            total= float(row["Total"])
            sale= sum(float(row["Total"]) for row in data)
            sale_summary = f"Total Sales: KES {sale}"
            sales.append(
                f"<tr>"
                f"<td>{name}</td>"
                f"<td>KES {total}</td>"
                f"</tr>"
            )
    text= "\n".join(f"{row['Name']}: {row['Total']}" for row in data)
    
    html_body = f"""
                 <html>
                    <body>
                        <p> Total sales: {sale_summary} </p>
                       <h2>Sales Summary</h2>
                         <table style="border="1" cellpadding="8"">
                            <thead>
                              <tr style="background:#1F4E79; color:white;">
                                 <th style="border: 1px solid #ccc; padding: 8px;">Name</th>
                                 <th style="border: 1px solid #ccc; padding: 8px;">Total</th>
                                </tr>
                            </thead>
                            <tbody>
                              {''.join(sales)}
                            </tbody>
                          </table>
                    </body>
                </html>
             """
    system_prompt="""You are a professional Sales Trend Analyzer
            Your Rules:
            1. Be brief and professional. Your answer should not be above four sentences.
            2. You analyze the weekly summary of the merged_files(), and provide a comment about the weekly sales.
            3. You only task is to provide analysis about the sales every end of week, do not go out of scope.
            4. Calculate the sum of Total and display the results.
            """
    if not data:
      raise ValueError("Merged CSV contains no data rows")

    print("Calling Anthropic...")
    try:
            response= client.messages.create(
                model="claude-haiku-4-5",
                max_tokens=512,
                system=system_prompt,
                messages=[{"role":"user","content":text}]
            )
            
            
    except anthropic.APIConnectionError:
            raise RuntimeError("Anthropic connection failed") 
    except anthropic.RateLimitError:
            raise RuntimeError("Anthropic rate limit reached") 
    except anthropic.AuthenticationError:
            raise RuntimeError("Anthropic authentication failed") 
    text_parts = [
                   block.text
                   for block in response.content
                   if block.type == "text"
                ]
    if not text_parts:
                 raise ValueError("Anthropic response contained no text block")

    reply = "\n".join(text_parts)
    print("Anthropic response received")
    email_address = os.getenv("EMAIL_ADDRESS")
    app_password = os.getenv("EMAIL_APP")


    msg= MIMEMultipart("alternative")
    msg["Subject"]= "Consolidated Weekly Report"
    msg["To"] = os.getenv("EMAIL_ADDRESS")
    msg.attach(MIMEText(html_body,"html"))
    msg.attach(MIMEText(reply,"plain", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com",465) as server:
                server.login(email_address, app_password)
                server.send_message(msg)
    print("Email sent successfully")

if __name__ == "__main__":
    logging.info("Report process started")
    try:
        schedule.every().day.at("18:00").do(process_file_daily)
        schedule.every().friday.at("18:00").do(merge_files, folder=Source)
        schedule.every().saturday.at("18:00").do(send_email, summary=Source)

        logging.info("Scheduler started: daily processing, Friday merge, Saturday email")
        print(f"Sales generator is running. Log file: {Log}")
        print("Scheduled jobs: daily at 18:00, Friday merge at 18:00, Saturday email at 18:00.")
        print("Keep this window open. Press Ctrl+C to stop.")

        while True:
            schedule.run_pending()
            time.sleep(30)
    except KeyboardInterrupt:
        logging.info("Report process stopped by user")
        print("\nSales generator stopped.")
    except Exception:
        logging.exception("Report process failed")
        
    else:
        logging.info("Report process completed successfully")
    
