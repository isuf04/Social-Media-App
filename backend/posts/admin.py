"""Admin panel — content moderation via Reports."""

from django.contrib import admin
from django.utils import timezone
from .models import Comment, Hashtag, Post, PostImage, PostLike, Report, SavedPost


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display  = ("id", "reporter", "post", "reason", "status", "created_at")
    list_filter   = ("status", "reason")
    search_fields = ("reporter__username", "post__caption")
    readonly_fields = ("reporter", "post", "reason", "details", "created_at")
    actions = ["mark_reviewed", "dismiss_report", "remove_post"]

    @admin.action(description="Mark selected reports as Reviewed")
    def mark_reviewed(self, request, queryset):
        queryset.update(status="reviewed", reviewed_at=timezone.now())

    @admin.action(description="Dismiss selected reports")
    def dismiss_report(self, request, queryset):
        queryset.update(status="dismissed", reviewed_at=timezone.now())

    @admin.action(description="Remove reported post and mark Removed")
    def remove_post(self, request, queryset):
        for report in queryset.select_related("post"):
            report.post.delete()
            report.status = "removed"
            report.reviewed_at = timezone.now()
            report.save()


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display  = ("id", "author", "caption_short", "created_at")
    search_fields = ("author__username", "caption")

    def caption_short(self, obj):
        return obj.caption[:60] if obj.caption else "—"
    caption_short.short_description = "Caption"


@admin.register(Hashtag)
class HashtagAdmin(admin.ModelAdmin):
    list_display  = ("name",)
    search_fields = ("name",)
