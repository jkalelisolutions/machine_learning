import anthropic
from click import prompt
from dotenv import load_dotenv
from pypdf import PdfReader
import os
from pathlib import Path
load_dotenv()
Source = Path.home() / "Downloads"

#Set up the API client
client = anthropic.Client(api_key=os.environ.get("ANTHROPIC_API"))
def get_pdf(file: Path):
    """
    Extracts text from a PDF file.

    Args:
        file (str): The path to the PDF file.

    Returns:
        str: The extracted text from the PDF file.
    """
    if not file.is_file():
        return {"text": "File not found"}
    else:

      reader = PdfReader(str(file))
      text = ""
      for page in reader.pages:
        text += page.extract_text()
    return {"text": text[:500]} #500 characters limit for the prompt

def get_answers(question:str):
    try:
     prompt="""
You are a helpful assistant that answers questions based on the context provided.
Question: {question}
You should only answer based on the context provided. If the answer is not contained within the context, respond with "I don't know."
"""
   
     response = client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=512,
            system=prompt,
            messages=[{"role":"user","content":question}]
        )
    except anthropic.APIConnectionError:
        return {"text": "Anthropic connection failed"}
    except anthropic.RateLimitError:
        return {"text": "Anthropic rate limit reached"}      
    except anthropic.AuthenticationError:
        return {"text": "Anthropic authentication failed"}

    text_parts = [
        block.text  
        for block in response.content
        if block.type == "text"
    ]
    if not text_parts:
        return {"text": "Anthropic response contained no text block"}
    return {"text": text_parts[0]}

def main():
    """
    Main function to run the PDF question-answering tool.
    """
    pdf_input = Path(prompt("Enter the path to the PDF file: ")).expanduser()
    pdf_file = pdf_input if pdf_input.is_absolute() else Source / pdf_input
    if not pdf_file.is_file():
        print("The specified file does not exist.")
        return

    pdf_content = get_pdf(pdf_file)
    print("PDF content extracted. You can now ask questions based on this content.")

    while True:
        question = prompt("Enter your question (or type 'exit' to quit): ")
        if question.lower() == 'exit':
            break
        answer = get_answers(pdf_content['text'] + "\n\n" + question)
        print(f"Answer: {answer['text']}")
        return answer
    return {"text": "Exited the question-answering tool."}

if __name__ == "__main__":
    main()


    

    