"""Mount the shared communication API for browsers and external clients."""

from django.urls import path

from . import views


urlpatterns = [
    path("support/", views.SupportView.as_view(), name="communication-support"),
    path("direct/", views.DirectView.as_view(), name="communication-direct"),
    path("colleagues/", views.ColleagueList.as_view(), name="communication-colleagues"),
    path("conversations/", views.ConversationList.as_view(), name="communication-conversations"),
    path("conversations/<uuid:thread_id>/", views.ConversationDetail.as_view(), name="communication-detail"),
    path("conversations/<uuid:thread_id>/messages/", views.MessageView.as_view(), name="communication-messages"),
    path("notifications/", views.NotificationList.as_view(), name="communication-notifications"),
    path("notifications/unread/", views.UnreadView.as_view(), name="communication-unread"),
    path("notifications/<uuid:notice_id>/read/", views.ReadView.as_view(), name="communication-read"),
]
