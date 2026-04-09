"""
Wallet Endpoints
Balance, top-up, withdraw, transactions
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.wallet import Wallet, Transaction, TransactionType, TransactionStatus
from app.schemas.wallet import WalletResponse, TransactionResponse
from app.services.payment_service import payment_service

router = APIRouter()

class PaymentRequest(BaseModel):
    amount: float
    provider: str  # opay, palmpay, moniepoint

class PaymentVerificationRequest(BaseModel):
    reference: str
    provider: str

@router.get("/", response_model=WalletResponse)
async def get_wallet(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user's wallet balance"""
    wallet = db.query(Wallet).filter(Wallet.user_id == current_user.id).first()
    if not wallet:
        # Create wallet if it doesn't exist
        wallet = Wallet(user_id=current_user.id)
        db.add(wallet)
        db.commit()
        db.refresh(wallet)
    
    return WalletResponse.from_orm(wallet)

@router.get("/transactions", response_model=List[TransactionResponse])
async def get_transactions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = 50
):
    """Get user's transaction history"""
    transactions = db.query(Transaction).filter(
        Transaction.user_id == current_user.id
    ).order_by(Transaction.created_at.desc()).limit(limit).all()
    
    return [TransactionResponse.from_orm(t) for t in transactions]

@router.post("/top-up")
async def create_payment(
    payment_request: PaymentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create payment link for wallet top-up"""
    
    # Validate amount
    if payment_request.amount < 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Minimum top-up amount is ₦100"
        )
    
    if payment_request.amount > 1000000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum top-up amount is ₦1,000,000"
        )
    
    # Check age verification
    if not current_user.is_adult:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You must be 18+ to make payments"
        )
    
    # Create payment with provider
    result = payment_service.create_payment(
        provider=payment_request.provider,
        amount=payment_request.amount,
        user=current_user
    )
    
    if not result.get("success"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error", "Payment creation failed")
        )
    
    # Create pending transaction record
    transaction = Transaction(
        user_id=current_user.id,
        type=TransactionType.DEPOSIT,
        amount=payment_request.amount,
        status=TransactionStatus.PENDING,
        description=f"Wallet top-up via {payment_request.provider.title()}",
        reference=result["reference"],
        provider=payment_request.provider
    )
    
    db.add(transaction)
    db.commit()
    
    return {
        "success": True,
        "payment_url": result["payment_url"],
        "reference": result["reference"],
        "provider": payment_request.provider,
        "amount": payment_request.amount,
        "expires_in": 1800,  # 30 minutes
        "message": "Redirecting to payment gateway..."
    }

@router.post("/verify-payment")
async def verify_payment(
    verification_request: PaymentVerificationRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Verify payment and update wallet"""
    
    # Find the transaction
    transaction = db.query(Transaction).filter(
        Transaction.reference == verification_request.reference,
        Transaction.user_id == current_user.id
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    if transaction.status == TransactionStatus.COMPLETED:
        return {
            "success": True,
            "message": "Payment already processed",
            "amount": transaction.amount,
            "status": "completed"
        }
    
    # Verify with payment provider
    verification_result = payment_service.verify_payment(
        provider=verification_request.provider,
        reference=verification_request.reference,
        db_session=db
    )
    
    if not verification_result.get("success"):
        # Update transaction as failed
        transaction.status = TransactionStatus.FAILED
        db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=verification_result.get("error", "Payment verification failed")
        )
    
    payment_status = verification_result.get("status", "").lower()
    
    if payment_status in ["success", "successful", "completed"]:
        # Process successful payment
        success, message = payment_service.process_successful_payment(
            db=db,
            user=current_user,
            amount=transaction.amount,
            reference=verification_request.reference,
            provider=verification_request.provider
        )
        
        if success:
            return {
                "success": True,
                "message": "Payment successful! Wallet updated.",
                "amount": transaction.amount,
                "status": "completed",
                "new_balance": db.query(Wallet).filter(Wallet.user_id == current_user.id).first().balance
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=message
            )
    
    elif payment_status in ["pending", "processing"]:
        return {
            "success": False,
            "message": "Payment is still processing. Please check again in a few minutes.",
            "status": "pending"
        }
    
    else:
        # Payment failed
        transaction.status = TransactionStatus.FAILED
        db.commit()
        
        return {
            "success": False,
            "message": "Payment failed or was cancelled",
            "status": "failed"
        }

@router.get("/payment-status/{reference}")
async def get_payment_status(
    reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get payment status by reference"""
    
    transaction = db.query(Transaction).filter(
        Transaction.reference == reference,
        Transaction.user_id == current_user.id
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found"
        )
    
    return {
        "reference": reference,
        "status": transaction.status.value,
        "amount": transaction.amount,
        "provider": transaction.provider,
        "created_at": transaction.created_at,
        "completed_at": transaction.completed_at
    }
