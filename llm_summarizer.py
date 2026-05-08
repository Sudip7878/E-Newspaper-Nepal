import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# Use Groq's OpenAI-compatible endpoint
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1",
)

MODEL = "openai/gpt-oss-120b"


def rewrite_in_nepali(article: dict) -> dict:
    """
    Takes a single scraped news article and rewrites it fully in Nepali.
    The goal is to maintain all facts but change the structure and wording 
    completely to avoid copyright issues.
    """
    if not article or "content" not in article:
        return {"error": "No article content provided", "rewritten": ""}

    prompt = f"""तपाईं एक अनुभवी नेपाली समाचार सम्पादक हुनुहुन्छ। तल दिइएको समाचार लेखलाई पुनः लेख्नुहोस् (Rewrite)।
तथ्यहरू र जानकारीहरू उस्तै राख्नुहोस्, तर वाक्य संरचना, शब्द चयन र प्रस्तुतीकरण पूर्ण रूपमा परिवर्तन गर्नुहोस् ताकि यो मौलिक लेख जस्तो देखियोस् र कपीराइट (Copyright) को समस्या नआओस्।

कठोर नियमहरू:
१. समाचारको शीर्षक आकर्षक र नयाँ बनाउनुहोस्।
२. समाचारलाई संक्षिप्त र सटीक राख्नुहोस् — अधिकतम ३-४ अनुच्छेद मात्र।
३. भाषा शुद्ध र आधिकारिक नेपाली हुनुपर्छ।
४. अन्त्यमा कुनै पनि निष्कर्ष (Conclusion), सारांश वाक्य, वा "यसरी..." / "अन्तमा..." जस्ता वाक्य थप्नु हुँदैन। समाचार मुख्य तथ्यहरूमा नै समाप्त हुनुपर्छ।
५. दिइएको सामग्रीमा अन्य सम्बन्धित समाचार वा लिङ्कहरू हुन सक्छन्। केवल 'शीर्षक' सँग सम्बन्धित मुख्य समाचारलाई मात्र पुनः लेख्नुहोस्। अन्य सामग्रीलाई बेवास्ता गर्नुहोस्।
६. अनावश्यक विस्तार नगर्नुहोस् — छोटो तर पूर्ण समाचार लेख्नुहोस्।

मूल समाचार विवरण:
शीर्षक: {article['title']}
स्रोत: {article.get('source', 'अज्ञात')}
लेखको सामग्री:
{article['content']}

तपाईंले पुनः लेखेको संक्षिप्त नेपाली समाचार लेख (निष्कर्ष बिना):"""

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=800,  # Keep news concise
            temperature=0.7,
        )
        rewritten_text = response.choices[0].message.content.strip()
        return {
            "title": article["title"],
            "url": article["url"],
            "source": article.get("source", ""),
            "rewritten_content": rewritten_text,
        }
    except Exception as e:
        return {"error": f"पुनः लेखनमा समस्या आयो: {e}", "rewritten_content": ""}
