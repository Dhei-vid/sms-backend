from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from .models import Chat, Message
from .serializers import ChatSerializer, MessageSerializer
from .services.embedding_service import EmbeddingService
from .services.chat_service import ChatService
import os
from django.conf import settings
from django.utils import timezone

embedding_service = EmbeddingService()
chat_service = ChatService()


class ChatView(APIView):
    permission_classes = [IsAuthenticated]

    async def get(self, request):
        user = request.user
        chats = await Chat.objects.filter(participants=user).order_by('-updated_at')
        serializer = ChatSerializer(chats, many=True)
        return Response({
            'success': True,
            'message': f'Found {len(chats)} chats',
            'data': serializer.data
        })

    async def post(self, request):
        data = request.data
        user = request.user

        # Extract parameters
        message = data.get('message')
        model_type = data.get('model_type', 'gemini-1.5-flash')
        use_embedded_data = data.get('use_embedded_data', False)
        chat_id = data.get('chat_id')
        title = data.get('title', 'New Chat')

        if not message:
            return Response({
                'success': False,
                'message': 'Message is required',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Get or create chat
            if chat_id:
                chat = await Chat.objects.aget(id=chat_id, participants=user)
            else:
                chat = await Chat.objects.acreate(title=title)
                await chat.participants.aadd(user)

            # Get embedded context if needed
            embedded_context = None
            if use_embedded_data:
                similar_docs = await embedding_service.similarity_search(message)
                if similar_docs['success']:
                    embedded_context = similar_docs['data'][0]['content']

            # Get chat history
            history_messages = await Message.objects.filter(chat=chat).order_by('created_at')
            history = [
                {
                    'role': msg.role,
                    'message': msg.content,
                    'model_type': msg.model_type
                }
                for msg in history_messages
            ]

            # Add user message to history
            user_message = await Message.objects.acreate(
                chat=chat,
                sender=user,
                content=message,
                role='user',
                model_type=model_type
            )

            # Get AI response
            ai_response = await chat_service.send_chat(
                message=message,
                model_type=model_type,
                history=history,
                use_embedded_data=use_embedded_data,
                embedded_context=embedded_context
            )

            if not ai_response['success']:
                raise Exception(ai_response['message'])

            # Save AI response
            ai_message = await Message.objects.acreate(
                chat=chat,
                sender=None,
                content=ai_response['data']['message'],
                role=ai_response['data']['role'],
                model_type=ai_response['data']['model_type']
            )

            # Update chat title if it's the first message
            if await history_messages.acount() == 0:
                chat.title = f"{title} - {timezone.now().strftime('%Y-%m-%d')}"
                await chat.asave()

            # Prepare response
            serializer = ChatSerializer(chat)
            return Response({
                'success': True,
                'message': 'Chat processed successfully',
                'data': serializer.data
            })

        except Exception as e:
            return Response({
                'success': False,
                'message': str(e),
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ChatDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, chat_id):
        user = request.user
        try:
            chat = Chat.objects.get(id=chat_id, participants=user)
            serializer = ChatSerializer(chat)
            return Response({
                'success': True,
                'message': 'Chat retrieved successfully',
                'data': serializer.data
            })
        except Chat.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Chat not found',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)

    def delete(self, request, chat_id):
        user = request.user
        try:
            chat = Chat.objects.get(id=chat_id, participants=user)
            chat.delete()
            return Response({
                'success': True,
                'message': 'Chat deleted successfully',
                'data': None
            })
        except Chat.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Chat not found',
                'data': None
            }, status=status.HTTP_404_NOT_FOUND)


class EmbeddingView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        files = request.FILES.getlist('files')
        results = []

        if not files:
            return Response({
                'success': False,
                'message': 'No files provided',
                'data': None
            }, status=status.HTTP_400_BAD_REQUEST)

        for file in files:
            # Save the file temporarily
            file_path = os.path.join(settings.MEDIA_ROOT, 'temp', file.name)
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            with open(file_path, 'wb+') as destination:
                for chunk in file.chunks():
                    destination.write(chunk)

            # Process the file
            result = embedding_service.process_file(file_path)
            if result:
                results.append(result)

            # Clean up
            os.remove(file_path)

        return Response({
            'success': True,
            'message': f'Processed {len(results)} files',
            'data': results
        })
