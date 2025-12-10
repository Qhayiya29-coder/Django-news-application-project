import logging
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
import requests

from .models import Article

logger = logging.getLogger('news')


@receiver(pre_save, sender=Article)
def track_approval_status(sender, instance, **kwargs):
    if instance.pk:
        try:
            old_instance = Article.objects.get(pk=instance.pk)
            instance._previous_is_approved = old_instance.is_approved
        except Article.DoesNotExist:
            instance._previous_is_approved = False
    else:
        instance._previous_is_approved = False


@receiver(post_save, sender=Article)
def handle_article_approval(sender, instance, created, **kwargs):
    previous_status = getattr(instance, '_previous_is_approved', False)
    if instance.is_approved and not previous_status and not created:
        logger.info(f"Article '{instance.title}' was approved. Sending notifications...")
        subscribers = []
        if instance.publisher:
            publisher_subscribers = instance.publisher.subscribers.filter(role='READER')
            subscribers.extend(publisher_subscribers)
        journalist_subscribers = instance.author.subscribers.filter(role='READER')
        subscribers.extend(journalist_subscribers)
        subscribers = list(set(subscribers))
        logger.info(f"Found {len(subscribers)} subscribers to notify")
        if subscribers and settings.EMAIL_HOST_USER:
            try:
                send_article_notification_email(instance, subscribers)
                logger.info(f"Successfully sent email notifications to {len(subscribers)} subscribers")
            except Exception as e:
                logger.error(f"Error sending email notifications: {str(e)}", exc_info=True)
        else:
            logger.warning("No subscribers found or email not configured")
        if settings.TWITTER_ACCESS_TOKEN:
            try:
                post_to_twitter(instance)
                logger.info("Successfully posted to Twitter/X")
            except Exception as e:
                logger.error(f"Error posting to Twitter/X: {str(e)}", exc_info=True)
        else:
            logger.warning("Twitter credentials not configured")


def send_article_notification_email(article, subscribers):
    subject = f"New Article: {article.title}"
    message = f"""
    A new article has been published:
    
    Title: {article.title}
    Author: {article.author.get_full_name() or article.author.username}
    Publisher: {article.publisher.name if article.publisher else 'Independent'}
    
    {article.content[:200]}...
    
    Read the full article at: http://your-domain.com/articles/{article.id}/
    """
    from_email = settings.DEFAULT_FROM_EMAIL
    recipient_list = [user.email for user in subscribers if user.email]
    if recipient_list:
        send_mail(
            subject=subject,
            message=message,
            from_email=from_email,
            recipient_list=recipient_list,
            fail_silently=False,
        )


def post_to_twitter(article):
    tweet_text = f"New Article: {article.title}\n\n"
    
    if article.publisher:
        tweet_text += f"By {article.author.get_full_name() or article.author.username} for {article.publisher.name}\n\n"
    else:
        tweet_text += f"By {article.author.get_full_name() or article.author.username} (Independent)\n\n"
    
    article_url = f"http://your-domain.com/articles/{article.id}/"
    tweet_text += article_url
    
    if len(tweet_text) > 280:
        max_title_length = 280 - len(tweet_text) + len(article.title)
        tweet_text = f"New Article: {article.title[:max_title_length-3]}...\n\n{article_url}"
    
    url = "https://api.twitter.com/2/tweets"
    
    headers = {
        "Authorization": f"Bearer {settings.TWITTER_BEARER_TOKEN}",
        "Content-Type": "application/json",
    }
    
    payload = {
        "text": tweet_text
    }
    
    if not settings.TWITTER_BEARER_TOKEN and settings.TWITTER_ACCESS_TOKEN:
        logger.warning("OAuth 1.0a not fully implemented. Please use Bearer Token or implement OAuth 1.0a properly.")
        return
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        response.raise_for_status()
        logger.info(f"Twitter post successful: {response.json()}")
    except requests.exceptions.RequestException as e:
        logger.error(f"Twitter API error: {str(e)}")
        raise
