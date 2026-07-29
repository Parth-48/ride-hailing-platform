from typing import Dict, List 
from fastapi import WebSocket

class ConnectionManager:

    def __init__(self):
        self._connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, trip_id: str, websocket: WebSocket) -> None:

        await websocket.accept()
        if trip_id not in self._connections:
            self._connections[trip_id] = []
        self._connections[trip_id].append(websocket)


    def disconnect(self, trip_id: str, websocket: WebSocket) -> None:

        if trip_id in self._connections:

            if websocket in self._connections[trip_id]:
                self._connections[trip_id].remove(websocket)
            
            if not self._connections[trip_id]:
                del self._connections[trip_id]


    async def broadcast_to_trip(self, trip_id: str, message: dict) -> None:

        if trip_id not in self._connections:
            return 

        dead_connections = []

        for websocket in self._connections[trip_id]:
            try:
                await websocket.send_json(message)
            except Exception:
                dead_connections.append(websocket)

        for dead in dead_connections:
            self.disconnect(trip_id, dead)


connection_manager = ConnectionManager()