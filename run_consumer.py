import redis
from app.ingestion.location_stream import RedisLocationStreamClient
from app.ingestion.location_consumer import LocationConsumer
from app.spatial.geo_index import RedisGeoIndexClient

redis_client = redis.Redis(host="localhost", port=6379, decode_responses=True, protocol=2)
stream_client = RedisLocationStreamClient(redis_client)
geo_index = RedisGeoIndexClient(redis_client)

consumer = LocationConsumer(stream_client=stream_client, geo_index=geo_index)

print("Consumer started, waiting for pings...")
consumer.run_forever()