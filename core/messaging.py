import pika
import json
import logging
from typing import Optional
from models.account import Account
from models.transaction import Transaction
from config import settings


logger = logging.getLogger(__name__)


class MessagePublisher:
    """
    RabbitMQ message publisher for banking events.
    Publishes account updates and transaction events to the banking.events exchange.
    """
    
    def __init__(self, rabbitmq_url: Optional[str] = None):
        """
        Initialize RabbitMQ connection and declare exchange.
        
        Args:
            rabbitmq_url: RabbitMQ connection URL (defaults to settings.RABBITMQ_URL)
        """
        self.rabbitmq_url = rabbitmq_url or settings.RABBITMQ_URL
        self.exchange_name = settings.RABBITMQ_EXCHANGE
        self.connection = None
        self.channel = None
        self._connect()
    
    def _connect(self):
        """Establish RabbitMQ connection and declare exchange."""
        try:
            # Create connection
            self.connection = pika.BlockingConnection(
                pika.URLParameters(self.rabbitmq_url)
            )
            self.channel = self.connection.channel()
            
            # Declare topic exchange with durable flag
            self.channel.exchange_declare(
                exchange=self.exchange_name,
                exchange_type='topic',
                durable=True
            )
            
            logger.info(f"Connected to RabbitMQ and declared exchange: {self.exchange_name}")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise
    
    def publish_account_updated(self, account: Account):
        """
        Publish account.balance.updated event.
        
        Args:
            account: Account instance with updated balance
        """
        message = {
            "event": "account.balance.updated",
            "account_id": account.entity_id,
            "new_balance": account.balance,
            "currency": account.currency.value,
            "version": account.version,
            "changed_by": account.changed_by_id,
            "changed_on": account.changed_on.isoformat() if account.changed_on else None
        }
        
        self._publish("account.balance.updated", message)
        logger.info(f"Published account.balance.updated event for account {account.entity_id}")
    
    def publish_transaction_created(self, transaction: Transaction):
        """
        Publish transaction.created event.
        
        Args:
            transaction: Transaction instance that was created
        """
        # Use transaction's to_dict() method for serialization
        message_data = transaction.to_dict()
        message = {
            "event": "transaction.created",
            **message_data
        }
        
        self._publish("transaction.created", message)
        logger.info(f"Published transaction.created event for transaction {transaction.id}")
    
    def _publish(self, routing_key: str, message: dict):
        """
        Publish message to exchange with persistent delivery.
        
        Args:
            routing_key: Routing key for the message
            message: Message payload as dictionary
        """
        try:
            self.channel.basic_publish(
                exchange=self.exchange_name,
                routing_key=routing_key,
                body=json.dumps(message),
                properties=pika.BasicProperties(
                    delivery_mode=2,  # Persistent message delivery
                    content_type='application/json'
                )
            )
        except Exception as e:
            logger.error(f"Failed to publish message with routing key {routing_key}: {e}")
            raise
    
    def close(self):
        """Close RabbitMQ connection."""
        if self.connection and not self.connection.is_closed:
            self.connection.close()
            logger.info("Closed RabbitMQ connection")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - close connection."""
        self.close()
