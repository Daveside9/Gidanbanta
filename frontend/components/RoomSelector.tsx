'use client';

import { useState, useEffect } from 'react';
import { api } from '@/lib/api';

interface RoomInfo {
  id: number;
  room_number: number;
  name: string;
  current_users: number;
  max_capacity: number;
  is_full: boolean;
  availability: string;
}

interface RoomSelectorProps {
  matchId: number;
  isOpen: boolean;
  onClose: () => void;
  onRoomSelected: (roomId: number) => void;
  availableRooms?: RoomInfo[];
}

export default function RoomSelector({ 
  matchId, 
  isOpen, 
  onClose, 
  onRoomSelected, 
  availableRooms = [] 
}: RoomSelectorProps) {
  const [rooms, setRooms] = useState<RoomInfo[]>(availableRooms);
  const [loading, setLoading] = useState(false);
  const [selectedRoomId, setSelectedRoomId] = useState<number | null>(null);

  useEffect(() => {
    if (isOpen && availableRooms.length === 0) {
      loadRooms();
    } else {
      setRooms(availableRooms);
    }
  }, [isOpen, matchId, availableRooms]);

  const loadRooms = async () => {
    setLoading(true);
    try {
      const response = await api.getMatchRooms(matchId);
      if (response.data) {
        setRooms(response.data as RoomInfo[]);
      }
    } catch (error) {
      console.error('Error loading rooms:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleRoomSelect = (roomId: number) => {
    setSelectedRoomId(roomId);
  };

  const handleJoinRoom = () => {
    if (selectedRoomId) {
      onRoomSelected(selectedRoomId);
      onClose();
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-navy-800 rounded-xl max-w-md w-full max-h-[80vh] overflow-hidden">
        {/* Header */}
        <div className="bg-navy-700 px-6 py-4 border-b border-navy-600">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-semibold text-white">Select a Room</h2>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-white transition-colors"
            >
              ✕
            </button>
          </div>
          <p className="text-gray-300 text-sm mt-1">
            Some rooms are full. Please select an available room to join.
          </p>
        </div>

        {/* Content */}
        <div className="p-6">
          {loading ? (
            <div className="text-center py-8">
              <div className="text-white">Loading rooms...</div>
            </div>
          ) : (
            <>
              {/* Room List */}
              <div className="space-y-3 mb-6">
                {rooms.map((room) => (
                  <div
                    key={room.id}
                    className={`
                      border rounded-lg p-4 cursor-pointer transition-all
                      ${room.is_full 
                        ? 'border-red-500/30 bg-red-500/10 cursor-not-allowed opacity-60' 
                        : selectedRoomId === room.id
                          ? 'border-primary-500 bg-primary-500/20'
                          : 'border-navy-600 bg-navy-700/50 hover:border-primary-400 hover:bg-primary-500/10'
                      }
                    `}
                    onClick={() => !room.is_full && handleRoomSelect(room.id)}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <h3 className="font-semibold text-white">{room.name}</h3>
                      <div className={`
                        px-2 py-1 rounded text-xs font-medium
                        ${room.is_full 
                          ? 'bg-red-500/20 text-red-400' 
                          : 'bg-green-500/20 text-green-400'
                        }
                      `}>
                        {room.is_full ? 'FULL' : 'AVAILABLE'}
                      </div>
                    </div>
                    
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-gray-300">
                        {room.current_users}/{room.max_capacity} users
                      </span>
                      <span className="text-gray-400">
                        {room.availability}
                      </span>
                    </div>

                    {/* Capacity Bar */}
                    <div className="mt-2">
                      <div className="w-full bg-navy-600 rounded-full h-2">
                        <div
                          className={`
                            h-2 rounded-full transition-all
                            ${room.is_full 
                              ? 'bg-red-500' 
                              : room.current_users / room.max_capacity > 0.8
                                ? 'bg-yellow-500'
                                : 'bg-green-500'
                            }
                          `}
                          style={{ 
                            width: `${(room.current_users / room.max_capacity) * 100}%` 
                          }}
                        />
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              {/* Actions */}
              <div className="flex gap-3">
                <button
                  onClick={onClose}
                  className="flex-1 px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-lg transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleJoinRoom}
                  disabled={!selectedRoomId}
                  className="flex-1 px-4 py-2 bg-primary-600 hover:bg-primary-700 disabled:bg-gray-600 disabled:cursor-not-allowed text-white rounded-lg transition-colors"
                >
                  Join Room
                </button>
              </div>

              {/* Refresh Button */}
              <button
                onClick={loadRooms}
                disabled={loading}
                className="w-full mt-3 px-4 py-2 bg-navy-700 hover:bg-navy-600 text-gray-300 hover:text-white rounded-lg transition-colors text-sm disabled:opacity-50"
              >
                {loading ? '🔄 Refreshing...' : '🔄 Refresh Rooms'}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}