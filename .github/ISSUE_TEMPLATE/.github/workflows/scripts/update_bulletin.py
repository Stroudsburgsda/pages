import os
import re
import sys
from google import genai

HTML_FILE = "index.html"


def strip_code_fences(text: str) -> str:
    """Remove markdown code fences if the model wraps the HTML output."""
    text = text.strip()
    text = re.sub(r"^```html\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^```\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable is missing.", file=sys.stderr)
        sys.exit(1)

    issue_body = os.environ.get("ISSUE_BODY", "").strip()
    if not issue_body:
        print("Error: ISSUE_BODY is empty.", file=sys.stderr)
        sys.exit(1)

    if not os.path.exists(HTML_FILE):
        print(f"Error: {HTML_FILE} not found in repository root.", file=sys.stderr)
        sys.exit(1)

    with open(HTML_FILE, "r", encoding="utf-8") as f:
        current_html = f.read()

    client = genai.Client(api_key=api_key)

    prompt = f"""
You are maintaining the digital church bulletin HTML page for Stroudsburg Seventh-day Adventist Church.

Update the CURRENT HTML below using the NEW WEEKLY ISSUE submission.

Strict Rules:
1. Preserve the entire CSS design system (:root variables, dark/blue/gold palette, Plus Jakarta Sans + Playfair Display fonts, Font Awesome icons, sticky nav, responsive grid layouts, and footer).
2. Update the `<title>`, hero date badge, hero headline/subtitle, and nav links to match the new Edition and Display Date.
3. Place the new announcements and feature articles into the matching section cards (Today at Stroudsburg, Midweek Momentum, Family Life Moment, Religious Liberty, Event Flyers, Quick Links, Upcoming Events Timeline, PA Conference Announcements).
4. Follow any explicit Flyer URLs & Special Instructions in the issue (e.g., adding new flyer images, removing expired events or closed registration links, keeping allergen warnings).
5. Preserve active upcoming events, recurring weekly rhythms, and ongoing flyers/conference announcements unless the issue specifically removes them or their date has clearly passed relative to the new Display Date.
6. Output ONLY the complete, valid HTML document starting with `<!DOCTYPE html>` and ending with `</html>`. Do not include commentary or markdown code fences.

=== CURRENT HTML ({HTML_FILE}) ===
{current_html}

=== NEW WEEKLY ISSUE ===
{issue_body}
"""

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )

    updated_html = strip_code_fences(response.text or "")

    # Safety check so a partial/corrupted response never overwrites the live site
    if not updated_html.startswith("<!DOCTYPE html") or "</html>" not in updated_html:
        print("Error: Generated output is not a complete HTML document. Aborting overwrite.", file=sys.stderr)
        sys.exit(1)

    with open(HTML_FILE, "w", encoding="utf-8") as f:
        f.write(updated_html + "\n")

    print(f"Successfully updated {HTML_FILE} ({len(updated_html)} bytes).")


if __name__ == "__main__":
    main()
