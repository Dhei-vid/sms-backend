from rest_framework.views import APIView
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from .models import Chat, Message
from .serializers import ChatSerializer, MessageSerializer, ChatRequestSerializer
from .services.embedding_service import EmbeddingService
from .services.chat_service import ChatService
import os
from django.conf import settings
from django.utils import timezone
from asgiref.sync import sync_to_async
from api.helpers import ApiResponse  # AsyncJWTAuthentication
from django.core.exceptions import ObjectDoesNotExist

embedding_service = EmbeddingService()
chat_service = ChatService()


class ChatView(APIView):
    permission_classes = [IsAuthenticated]

    # async def get(self, request):
    #     try:
    #         user = request.user
    #         chats = await sync_to_async(list)(Chat.objects.filter(participants=user).order_by('-updated_at'))
    #         serializer = ChatSerializer(chats, many=True)
    #
    #         return ApiResponse(
    #             success=True,
    #             message=f'Found {len(chats)} chats',
    #             data=serializer.data
    #         )
    #     except Exception as e:
    #         return ApiResponse(
    #             success=False,
    #             message=str(e),
    #             data=None,
    #             status=status.HTTP_500_INTERNAL_SERVER_ERROR
    #         )

    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        user = request.user
        if serializer.is_valid():
            data = serializer.validated_data
            chat_id = data.get('id')
            chat_title = data.get('title')
            model_type = data.get('model_type')
            use_embedded_data = data.get('use_embedded_data')
            message = data['message']
            save_chat = data.get('save_chat')
            user_role = 'user'

            if chat_id:
                print("If Entered")
                chat = Chat.objects.get(id=str(chat_id).upper(), participants=user)
            else:
                chat = Chat.objects.create(title=chat_title)
                chat.participants.add(user)

            try:
                embedded_context = None
                if use_embedded_data:
                    similar_docs = embedding_service.similarity_search(message)
                    if similar_docs['success']:
                        embedded_context = similar_docs['data'][0]['content']

                history_messages = Message.objects.filter(chat=chat).order_by('created_at')
                history = [
                    {
                        'role': user_role,
                        'message': message,
                        'model_type': model_type
                    }
                    for msg in history_messages
                ]

                user_message = Message.objects.create(
                    chat=chat,
                    sender=user,
                    content=message,
                    role=user_role,
                    model_type=model_type
                )

                ai_response = chat_service.send_chat(
                    message=message,
                    model_type=model_type,
                    history=history,
                    use_embedded_data=use_embedded_data,
                    embedded_context= embedded_context
                )

                if not ai_response['success']:
                    raise Exception(ai_response['message'])

                ai_message = Message.objects.create(
                    chat=chat,
                    sender=None,
                    content=ai_response['data']['message'],
                    role=ai_response['data']['role'],
                    model_type=ai_response['data']['model_type']
                )

                if history_messages.count() == 0:
                    chat.title = f"{chat_title} - {timezone.now().strftime('%Y-%m-%d')}"
                chat.messages = [ai_message, user_message, *history_messages]
                chat.save()

                serializer = ChatSerializer(chat)
                return ApiResponse.success(
                    message='Chat processed successfully',
                    data=serializer.data
                )

            except Exception as e:
                return ApiResponse.error(
                    error=str(e),
                    http_data=None,
                    http_status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )


class ChatDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, chat_id):
        user = request.user
        try:
            chat = Chat.objects.get(id=chat_id, participants=user)
            serializer = ChatSerializer(chat)
            return ApiResponse(
                success=True,
                message='Chat retrieved successfully',
                data=serializer.data
            )
        except Chat.DoesNotExist:
            return ApiResponse(
                success=False,
                message='Chat not found',
                data=None,
                status=status.HTTP_404_NOT_FOUND
            )

    def delete(self, request, chat_id):
        user = request.user
        try:
            chat = Chat.objects.get(id=chat_id, participants=user)
            chat.delete()
            return ApiResponse(
                success=True,
                message='Chat deleted successfully',
                data=None
            )
        except Chat.DoesNotExist:
            return ApiResponse(
                success=False,
                message='Chat not found',
                data=None,
                status=status.HTTP_404_NOT_FOUND
            )


class EmbeddingView(APIView):
    # authentication_classes = [AsyncJWTAuthentication]
    permission_classes = [IsAuthenticated]

    async def post(self, request):
        data_folder = os.path.join(settings.BASE_DIR, 'data')
        file_names = request.data.get('files', [])
        results = []

        try:
            if not os.path.exists(data_folder):
                return await ApiResponse.error(
                    error='Data folder not found',
                    http_data=None,
                    http_status=status.HTTP_404_NOT_FOUND,
                    http_async=True
                )

            if file_names:
                files_to_process = [
                    f for f in os.listdir(data_folder)
                    if f in file_names and os.path.isfile(os.path.join(data_folder, f))
                ]
                if not files_to_process:
                    return await ApiResponse.error(
                        error='No matching files found in data folder',
                        http_data=None,
                        http_status=status.HTTP_404_NOT_FOUND,
                        http_async=True
                    )
            else:
                files_to_process = [
                    f for f in os.listdir(data_folder)
                    if os.path.isfile(os.path.join(data_folder, f))
                ]
                if not files_to_process:
                    return await ApiResponse.error(
                        error='No files found in data folder',
                        http_data=None,
                        http_status=status.HTTP_404_NOT_FOUND,
                        http_async=True
                    )

            for file_name in files_to_process:
                file_path = os.path.join(data_folder, file_name)
                result = await embedding_service.process_file(file_path)
                if result['success']:
                    results.append(result['data'])

            return await ApiResponse.success(
                message=f'Processed {len(results)} files',
                data=results,
                http_async=True
            )

        except Exception as e:
            return await ApiResponse.error(
                error=str(e),
                http_data=None,
                http_async=True
            )

