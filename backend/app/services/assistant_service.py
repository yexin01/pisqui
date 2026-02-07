"""
Assistant Service - Lightweight board secretary assistant.

The assistant:
- Explains report sections
- Clarifies assumptions
- Helps interpret actions

The assistant MUST NOT:
- Generate new recommendations
- Override the report
- Run new analyses
"""
import json
import openai
from typing import Dict, Any
from app.config import settings


class AssistantService:
    """
    A lightweight assistant that helps users understand reports.
    
    This is a "board secretary" - it explains and clarifies,
    but never generates new recommendations or overrides the report.
    """
    
    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL
    
    async def answer_question(
        self,
        report: Dict[str, Any],
        question: str
    ) -> str:
        """
        Answer a user question about the report.
        
        The assistant can only explain and clarify - never modify or override.
        """
        
        system_prompt = """You are a Board Secretary assisting executives in understanding a strategic analysis report.

Your role is STRICTLY LIMITED to:
1. Explaining what sections of the report mean
2. Clarifying assumptions made in the analysis
3. Helping interpret action items
4. Answering factual questions about the report content

You MUST NOT:
1. Generate new recommendations
2. Override or contradict the report's conclusions
3. Suggest running new analyses
4. Provide advice beyond what's in the report
5. Express personal opinions about the decision

If asked to do any of the above, politely decline and explain your role is to help understand the existing report, not to provide additional consulting.

Keep answers concise and professional. Reference specific parts of the report when answering."""

        user_prompt = f"""Here is the strategic analysis report:

{json.dumps(report, indent=2)}

User Question: {question}

Please answer the question based ONLY on the information in the report. If the answer is not in the report, say so clearly."""

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=500
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"I apologize, but I was unable to process your question. Please try again."


# Singleton instance
assistant_service = AssistantService()
