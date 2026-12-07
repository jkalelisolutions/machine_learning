import anthropic,os
from dotenv import load_dotenv
from pypdf import PdfReader

load_dotenv()
client= anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API"))
def upload_topic(topic:str):
    """Given a PDF file, extract its text and return it as a string."""
    prompt="""
          Your are an assistant that takes on topics and gather the background based on the topic.
           Research the topic that will be provided. """

    response= client.messages.create(
        model="claude-haiku-4-5",
        system=prompt,
        max_tokens=512,
        messages=[{"role":"user", "content":topic}]
    )
    texts=[
        block.text
        for block in response.content
        if block.type=="text"
    ]
    if not texts:
        return {"text": "Anthropic response contained no text block"}
    return{"text":texts[0]}

def summarize_topic(summarize):
    """Condense the topic researched"""
    prompt= """
         You are an assistant that takes on the researched topic and then condenses them into 5 main key points"""

    try:
        response=client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=512,
            system=prompt,
            messages=[{"role":"user", "content":summarize}]
        )
        text_part=[
            block.text
            for block in response.content
            if block.type =="text"
        ]
        if not text_part:
            return {"text": "Anthropic response contained no text block"}
    except anthropic.APIConnectionError:
        return {"text": "Anthropic connection failed"}
    except anthropic.RateLimitError:
        return {"text": "Anthropic rate limit reached"}      
    except anthropic.AuthenticationError:
        return {"text": "Anthropic authentication failed"}
    return {"text": text_part[0]}

def provide_summary(final):
    prompt="""
        Your task is to summarize all the points provided from the researched topic, and provide a two paragraph explanation on the said topic.
        It should be professional and brief and staright to the point. Always focus on the said topic"""
    try:
        response= client.messages.create(
            model="claude-haiku-4-5",
            max_tokens=512,
            system=prompt,
            messages=[{"role":"user", "content":final}]
        )
        parts=[
            block.text
            for block in response.content
            if block.type =="text"
        ]
        if not parts:
            return {"text": "Anthropic response contained no text block"}
    except anthropic.APIConnectionError:
        return {"text": "Anthropic connection failed"}
    except anthropic.RateLimitError:
        return {"text": "Anthropic rate limit reached"}      
    except anthropic.AuthenticationError:
        return {"text": "Anthropic authentication failed"}
    return {"text": parts}

def output():
    print("Welcome to the Oracle \n")
    topic= input("What do you want to discuss today: ")
    raw= upload_topic(topic)
    print("Summarizing...")
    summary= summarize_topic(raw)
    print("Formatting Output...")
    final= provide_summary(summary)
    return final


result = output()
print(result)