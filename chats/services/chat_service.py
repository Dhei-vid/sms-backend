from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain.schema import HumanMessage, AIMessage, SystemMessage
from django.conf import settings
from rest_framework.exceptions import APIException
from typing import List, Dict, Optional


class ChatService:
    gemini_pro = "gemini-1.5-pro"
    gemini_1_5_flash = "gemini-1.5-flash"
    llama3_8b_8192 = "llama3-8b-8192"
    llama3_70b_8192 = "llama3-70b-8192"
    mixtral_8x7b_32768 = "mixtral-8x7b-32768"
    GEMINI_MODELS = [gemini_pro, gemini_1_5_flash]
    GROQ_MODELS = [llama3_8b_8192, llama3_70b_8192, mixtral_8x7b_32768]

    CHAT_MODELS = [
        *GEMINI_MODELS,
        *GROQ_MODELS
    ]

    def __init__(self):
        self.gemini = ChatGoogleGenerativeAI if hasattr(settings, 'GEMINI_API_KEY') else None
        self.groq = ChatGroq if hasattr(settings, 'GROQ_API_KEY') else None

    def format_history(self, history: List[Dict]) -> List:
        try:
            formatted = []
            for msg in history:
                if msg['role'] == 'user':
                    formatted.append(HumanMessage(content=msg['message']))
                elif msg['role'] == 'model':
                    formatted.append(AIMessage(content=msg['message']))
                elif msg['role'] == 'system':
                    formatted.append(SystemMessage(content=msg['message']))
            return {
                'success': True,
                'message': 'History formatted successfully',
                'data': formatted
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Error formatting history: {str(e)}',
                'data': None
            }

    async def send_chat(
            self,
            message: str,
            model_type: str,
            history: List[Dict] = [],
            use_embedded_data: bool = False,
            embedded_context: Optional[str] = None
    ):
        try:
            if use_embedded_data and embedded_context:
                history.insert(0, {
                    'role': 'system',
                    'message': f"Here is some relevant context:\n{embedded_context}"
                })

            formatted_history_response = self.format_history(history)
            if not formatted_history_response['success']:
                return formatted_history_response

            formatted_history = formatted_history_response['data']

            if model_type in self.GEMINI_MODELS and self.gemini:
                model = self.gemini(model=model_type, temperature=0.7)
                response = await model.agenerate([HumanMessage(content=message)])
                return {
                    'success': True,
                    'message': 'Chat processed successfully',
                    'data': {
                        'role': 'model',
                        'message': response.generations[0][0].text,
                        'model_type': model_type
                    }
                }

            elif model_type in self.GROQ_MODELS and self.groq:
                model = self.groq(model_name=model_type, temperature=0.7)
                response = await model.agenerate([HumanMessage(content=message)])
                return {
                    'success': True,
                    'message': 'Chat processed successfully',
                    'data': {
                        'role': 'model',
                        'message': response.generations[0][0].text,
                        'model_type': model_type
                    }
                }

            else:
                return {
                    'success': False,
                    'message': f'Unsupported model type: {model_type}',
                    'data': None
                }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error in send_chat: {str(e)}',
                'data': None
            }
