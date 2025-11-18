import pika
import json
import logging
from typing import Optional
from config import settings

logger = logging.getLogger(__name__)


class RabbitMQConnection:
    
    def __init__(self, url: Optional[str] = None):
        """
        Args:
            url: RabbitMQ connection URL. Defaults to settings.RABBITMQ_URL
        """
        self.url = url or settings.RABBITMQ_URL
        self.connection: Optional[pika.BlockingConnection] = None
        self.channel: Optional[pika.channel.Channel] = None
        self._setup_connection()
    
    def _setup_connection(self) -> None:
        """Establish connection and declare exchange."""
        try:
            self.connection = pika.BlockingConnection(
                pika.URLParameters(self.url)
            )
            self.channel = self.connection.channel()
            
            # Declare the banking events exchange
            self.channel.exchange_declare(
                exchange=settings.RABBITMQ_EXCHANGE,
                exchange_type='topic',
                durable=True
            )
            
            logger.info(f"RabbitMQ connection established to {self.url}")
            logger.info(f"Exchange '{settings.RABBITMQ_EXCHANGE}' declared")
            
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise
    
    def publish(self, routing_key: str, message: dict) -> None:
        """
        Publish a message to the exchange.
        
        Args:
            routing_key: Routing key for the message
            message: Message payload as dictionary
        """
        if not self.channel:
            raise RuntimeError("RabbitMQ channel not initialized")
        
        try:
            self.channel.basic_publish(
                exchange=settings.RABBITMQ_EXCHANGE,
                routing_key=routing_key,
                body=json.dumps(message),
                properties=pika.BasicProperties(
                    delivery_mode=2,  # Persistent message
                    content_type='application/json'
                )
            )
            logger.debug(f"Published message to {routing_key}: {message}")
            
        except Exception as e:
            logger.error(f"Failed to publish message: {e}")
            raise
    
    def close(self) -> None:
        """Close the RabbitMQ connection."""
        if self.connection and not self.connection.is_closed:
            self.connection.close()
            logger.info("RabbitMQ connection closed")


# Global RabbitMQ connection instance
_rabbitmq_connection: Optional[RabbitMQConnection] = None


def get_rabbitmq_connection() -> RabbitMQConnection:
    """
    Get or create the global RabbitMQ connection.
    
    Returns:
        RabbitMQConnection instance
    """
    global _rabbitmq_connection
    
    if _rabbitmq_connection is None:
        _rabbitmq_connection = RabbitMQConnection()
    
    return _rabbitmq_connection


def close_rabbitmq_connection() -> None:
    """Close the global RabbitMQ connection."""
    global _rabbitmq_connection
    
    if _rabbitmq_connection:
        _rabbitmq_connection.close()
        _rabbitmq_connection = None
