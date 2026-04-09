"""
Payment Service
Handles integration with Nigerian payment providers (Opay, PalmPay, Moniepoint)
"""
import logging
import requests
import hashlib
import hmac
import uuid
from typing import Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.wallet import Transaction, TransactionType, TransactionStatus
from app.models.user import User

logger = logging.getLogger(__name__)

class PaymentProvider:
    """Base payment provider class"""
    
    def __init__(self, name: str, api_key: str, merchant_id: str, base_url: str):
        self.name = name
        self.api_key = api_key
        self.merchant_id = merchant_id
        self.base_url = base_url
    
    def generate_reference(self) -> str:
        """Generate unique payment reference"""
        return f"MH_{self.name.upper()}_{uuid.uuid4().hex[:12]}"
    
    def create_payment_link(self, amount: float, user_email: str, reference: str) -> Dict[str, Any]:
        """Create payment link - to be implemented by subclasses"""
        raise NotImplementedError
    
    def verify_payment(self, reference: str) -> Dict[str, Any]:
        """Verify payment status - to be implemented by subclasses"""
        raise NotImplementedError

class OpayProvider(PaymentProvider):
    """Opay payment provider"""
    
    def __init__(self):
        super().__init__(
            name="opay",
            api_key=settings.OPAY_API_KEY or "dev-opay-key",
            merchant_id=settings.OPAY_MERCHANT_ID or "dev-merchant-id",
            base_url="https://sandboxapi.opaycheckout.com"  # Use sandbox for testing
        )
        self.is_development = not settings.OPAY_API_KEY or settings.OPAY_API_KEY == "dev-opay-key"
    
    def create_payment_link(self, amount: float, user_email: str, reference: str) -> Dict[str, Any]:
        """Create Opay payment link"""
        
        # Development mode - return mock payment URL
        if self.is_development:
            return {
                "success": True,
                "payment_url": f"{settings.FRONTEND_URL}/wallet/mock-payment?reference={reference}&amount={amount}&provider=opay",
                "reference": reference,
                "provider": "opay",
                "mock": True
            }
        
        try:
            # Convert amount to kobo (Opay uses kobo)
            amount_kobo = int(amount * 100)
            
            payload = {
                "reference": reference,
                "amount": amount_kobo,
                "currency": "NGN",
                "country": "NG",
                "userInfo": {
                    "userEmail": user_email,
                    "userName": user_email.split('@')[0]
                },
                "product": {
                    "name": "MatchHang Wallet Top-up",
                    "description": f"Wallet top-up of ₦{amount}"
                },
                "callbackUrl": f"{settings.FRONTEND_URL}/wallet/callback",
                "returnUrl": f"{settings.FRONTEND_URL}/wallet?payment=success&reference={reference}&provider=opay",
                "expireAt": int((datetime.utcnow() + timedelta(minutes=30)).timestamp())
            }
            
            # Generate signature
            signature = self._generate_signature(payload)
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "MerchantId": self.merchant_id,
                "Content-Type": "application/json"
            }
            
            response = requests.post(
                f"{self.base_url}/api/v3/cashier/initialize",
                json=payload,
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("code") == "00000":
                    return {
                        "success": True,
                        "payment_url": data["data"]["cashierUrl"],
                        "reference": reference,
                        "provider": "opay"
                    }
            
            logger.error(f"Opay payment creation failed: {response.text}")
            return {
                "success": False,
                "error": "Failed to create payment link",
                "provider": "opay"
            }
            
        except Exception as e:
            logger.error(f"Opay payment error: {e}")
            return {
                "success": False,
                "error": str(e),
                "provider": "opay"
            }
    
    def verify_payment(self, reference: str, db_session=None) -> Dict[str, Any]:
        """Verify Opay payment"""
        
        # Development mode - return mock success with actual amount from transaction
        if self.is_development:
            if db_session:
                from app.models.wallet import Transaction
                transaction = db_session.query(Transaction).filter(
                    Transaction.reference == reference
                ).first()
                amount = transaction.amount if transaction else 100.0
            else:
                amount = 100.0
                
            return {
                "success": True,
                "status": "success",
                "amount": amount,
                "reference": reference,
                "provider": "opay",
                "mock": True
            }
        
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "MerchantId": self.merchant_id
            }
            
            response = requests.get(
                f"{self.base_url}/api/v3/cashier/status",
                params={"reference": reference, "country": "NG"},
                headers=headers,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("code") == "00000":
                    payment_data = data["data"]
                    return {
                        "success": True,
                        "status": payment_data.get("status", "").lower(),
                        "amount": payment_data.get("amount", 0) / 100,  # Convert from kobo
                        "reference": reference,
                        "provider": "opay"
                    }
            
            return {
                "success": False,
                "error": "Payment verification failed",
                "provider": "opay"
            }
            
        except Exception as e:
            logger.error(f"Opay verification error: {e}")
            return {
                "success": False,
                "error": str(e),
                "provider": "opay"
            }
    
    def _generate_signature(self, payload: Dict[str, Any]) -> str:
        """Generate Opay signature"""
        # This is a simplified signature generation
        # In production, follow Opay's exact signature requirements
        message = f"{payload['reference']}{payload['amount']}{self.merchant_id}"
        return hmac.new(
            self.api_key.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()

class PalmPayProvider(PaymentProvider):
    """PalmPay payment provider"""
    
    def __init__(self):
        super().__init__(
            name="palmpay",
            api_key=settings.PALMPAY_API_KEY or "dev-palmpay-key",
            merchant_id=settings.PALMPAY_MERCHANT_ID or "dev-palmpay-merchant",
            base_url="https://api.palmpay.com"  # Use actual PalmPay API URL
        )
        self.is_development = not settings.PALMPAY_API_KEY or settings.PALMPAY_API_KEY == "dev-palmpay-key"
    
    def create_payment_link(self, amount: float, user_email: str, reference: str) -> Dict[str, Any]:
        """Create PalmPay payment link"""
        try:
            # Development mode - return mock payment URL
            return {
                "success": True,
                "payment_url": f"{settings.FRONTEND_URL}/wallet/mock-payment?reference={reference}&amount={amount}&provider=palmpay",
                "reference": reference,
                "provider": "palmpay",
                "mock": True
            }
            
        except Exception as e:
            logger.error(f"PalmPay payment error: {e}")
            return {
                "success": False,
                "error": str(e),
                "provider": "palmpay"
            }
    
    def verify_payment(self, reference: str, db_session=None) -> Dict[str, Any]:
        """Verify PalmPay payment"""
        try:
            # Mock verification for development
            if db_session:
                from app.models.wallet import Transaction
                transaction = db_session.query(Transaction).filter(
                    Transaction.reference == reference
                ).first()
                amount = transaction.amount if transaction else 100.0
            else:
                amount = 100.0
                
            return {
                "success": True,
                "status": "success",
                "amount": amount,
                "reference": reference,
                "provider": "palmpay",
                "mock": True
            }
            
        except Exception as e:
            logger.error(f"PalmPay verification error: {e}")
            return {
                "success": False,
                "error": str(e),
                "provider": "palmpay"
            }

class MoniepointProvider(PaymentProvider):
    """Moniepoint payment provider"""
    
    def __init__(self):
        super().__init__(
            name="moniepoint",
            api_key=settings.MONIEPOINT_API_KEY or "dev-moniepoint-key",
            merchant_id="",  # Moniepoint may not use merchant_id
            base_url="https://api.moniepoint.com"
        )
        self.is_development = not settings.MONIEPOINT_API_KEY or settings.MONIEPOINT_API_KEY == "dev-moniepoint-key"
    
    def create_payment_link(self, amount: float, user_email: str, reference: str) -> Dict[str, Any]:
        """Create Moniepoint payment link"""
        try:
            # Development mode - return mock payment URL
            return {
                "success": True,
                "payment_url": f"{settings.FRONTEND_URL}/wallet/mock-payment?reference={reference}&amount={amount}&provider=moniepoint",
                "reference": reference,
                "provider": "moniepoint",
                "mock": True
            }
            
        except Exception as e:
            logger.error(f"Moniepoint payment error: {e}")
            return {
                "success": False,
                "error": str(e),
                "provider": "moniepoint"
            }
    
    def verify_payment(self, reference: str, db_session=None) -> Dict[str, Any]:
        """Verify Moniepoint payment"""
        try:
            # Mock verification for development
            if db_session:
                from app.models.wallet import Transaction
                transaction = db_session.query(Transaction).filter(
                    Transaction.reference == reference
                ).first()
                amount = transaction.amount if transaction else 100.0
            else:
                amount = 100.0
                
            return {
                "success": True,
                "status": "success",
                "amount": amount,
                "reference": reference,
                "provider": "moniepoint",
                "mock": True
            }
            
        except Exception as e:
            logger.error(f"Moniepoint verification error: {e}")
            return {
                "success": False,
                "error": str(e),
                "provider": "moniepoint"
            }

class PaymentService:
    """Main payment service that manages all providers"""
    
    def __init__(self):
        self.providers = {
            "opay": OpayProvider(),
            "palmpay": PalmPayProvider(),
            "moniepoint": MoniepointProvider()
        }
    
    def create_payment(self, provider: str, amount: float, user: User) -> Dict[str, Any]:
        """Create payment with specified provider"""
        if provider not in self.providers:
            return {
                "success": False,
                "error": f"Unsupported payment provider: {provider}"
            }
        
        if amount < 100:
            return {
                "success": False,
                "error": "Minimum top-up amount is ₦100"
            }
        
        if not user.is_adult:
            return {
                "success": False,
                "error": "You must be 18+ to make payments"
            }
        
        provider_instance = self.providers[provider]
        reference = provider_instance.generate_reference()
        
        result = provider_instance.create_payment_link(
            amount=amount,
            user_email=user.email,
            reference=reference
        )
        
        if result.get("success"):
            result["amount"] = amount
            result["user_id"] = user.id
        
        return result
    
    def verify_payment(self, provider: str, reference: str, db_session=None) -> Dict[str, Any]:
        """Verify payment with specified provider"""
        if provider not in self.providers:
            return {
                "success": False,
                "error": f"Unsupported payment provider: {provider}"
            }
        
        provider_instance = self.providers[provider]
        return provider_instance.verify_payment(reference, db_session)
    
    def process_successful_payment(
        self, 
        db: Session, 
        user: User, 
        amount: float, 
        reference: str, 
        provider: str
    ) -> Tuple[bool, str]:
        """Process successful payment and update wallet"""
        try:
            # Get or create wallet
            from app.models.wallet import Wallet
            wallet = db.query(Wallet).filter(Wallet.user_id == user.id).first()
            if not wallet:
                wallet = Wallet(user_id=user.id)
                db.add(wallet)
            
            # Update wallet balance
            wallet.balance += amount
            wallet.deposited_amount += amount
            
            # Create transaction record
            transaction = Transaction(
                user_id=user.id,
                type=TransactionType.DEPOSIT,
                amount=amount,
                status=TransactionStatus.COMPLETED,
                description=f"Wallet top-up via {provider.title()}",
                reference=reference,
                provider=provider
            )
            
            db.add(transaction)
            db.commit()
            
            logger.info(f"Payment processed: {reference} - ₦{amount} for user {user.id}")
            return True, "Payment processed successfully"
            
        except Exception as e:
            logger.error(f"Payment processing error: {e}")
            db.rollback()
            return False, f"Failed to process payment: {str(e)}"

# Global payment service instance
payment_service = PaymentService()