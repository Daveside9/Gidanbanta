'use client';

import { useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';

export default function MockPaymentPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [loading, setLoading] = useState(false);
  
  const reference = searchParams.get('reference');
  const amount = searchParams.get('amount');
  const provider = searchParams.get('provider');

  const handlePaymentSuccess = () => {
    setLoading(true);
    // Simulate payment processing delay
    setTimeout(() => {
      router.push(`/wallet?payment=success&reference=${reference}&provider=${provider}`);
    }, 2000);
  };

  const handlePaymentFailure = () => {
    router.push(`/wallet?payment=failed&reference=${reference}&provider=${provider}`);
  };

  const handleCancel = () => {
    router.push('/wallet');
  };

  if (!reference || !amount || !provider) {
    return (
      <div className="min-h-screen bg-navy flex items-center justify-center">
        <div className="text-center">
          <div className="text-red-400 text-xl mb-4">❌ Invalid Payment Link</div>
          <button
            onClick={() => router.push('/wallet')}
            className="px-6 py-3 bg-primary hover:bg-primary-600 text-white rounded-lg"
          >
            Return to Wallet
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-navy flex items-center justify-center p-4">
      <div className="bg-white rounded-lg shadow-2xl max-w-md w-full p-8">
        {/* Provider Header */}
        <div className="text-center mb-8">
          <div className="text-4xl mb-4">
            {provider === 'opay' && '🟢'}
            {provider === 'palmpay' && '🟣'}
            {provider === 'moniepoint' && '🔵'}
          </div>
          <h1 className="text-2xl font-bold text-gray-800 mb-2">
            {provider.charAt(0).toUpperCase() + provider.slice(1)} Payment
          </h1>
          <div className="text-sm text-gray-600">
            Mock Payment Gateway - Development Mode
          </div>
        </div>

        {/* Payment Details */}
        <div className="bg-gray-50 rounded-lg p-6 mb-6">
          <div className="flex justify-between items-center mb-4">
            <span className="text-gray-600">Merchant:</span>
            <span className="font-semibold">MatchHang</span>
          </div>
          <div className="flex justify-between items-center mb-4">
            <span className="text-gray-600">Amount:</span>
            <span className="font-bold text-2xl text-green-600">₦{amount}</span>
          </div>
          <div className="flex justify-between items-center mb-4">
            <span className="text-gray-600">Reference:</span>
            <span className="font-mono text-sm">{reference}</span>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-600">Description:</span>
            <span className="text-sm">Wallet Top-up</span>
          </div>
        </div>

        {/* Mock Payment Options */}
        <div className="space-y-4">
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <div className="text-sm text-blue-800 mb-2">
              🧪 This is a mock payment page for development testing
            </div>
            <div className="text-xs text-blue-600">
              Choose an outcome to test the payment flow
            </div>
          </div>

          {loading ? (
            <div className="text-center py-8">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-green-600 mx-auto mb-4"></div>
              <div className="text-gray-600">Processing payment...</div>
            </div>
          ) : (
            <>
              <button
                onClick={handlePaymentSuccess}
                className="w-full bg-green-600 hover:bg-green-700 text-white font-bold py-4 px-6 rounded-lg transition-all transform hover:scale-105"
              >
                ✅ Simulate Successful Payment
              </button>

              <button
                onClick={handlePaymentFailure}
                className="w-full bg-red-600 hover:bg-red-700 text-white font-bold py-4 px-6 rounded-lg transition-all transform hover:scale-105"
              >
                ❌ Simulate Failed Payment
              </button>

              <button
                onClick={handleCancel}
                className="w-full bg-gray-500 hover:bg-gray-600 text-white font-bold py-3 px-6 rounded-lg transition-all"
              >
                Cancel Payment
              </button>
            </>
          )}
        </div>

        {/* Footer */}
        <div className="mt-8 text-center text-xs text-gray-500">
          <div className="mb-2">🔒 Secure Payment Gateway</div>
          <div>Powered by {provider.charAt(0).toUpperCase() + provider.slice(1)} (Mock)</div>
        </div>
      </div>
    </div>
  );
}