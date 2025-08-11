import logging
logging.basicConfig(level=logging.INFO, filename="py_log.log",filemode="w")
logging.info("test")
import socketio

logging.info("client")
sio = socketio.Client()
logging.info("client ok")

@sio.on('response')
def on_response(data):
    logging.info('received response: ' + data['data'])
    sio.disconnect()
logging.info("on_response ok")

try:
    logging.info("try ok")
    sio.connect('http://localhost:5000')
    logging.info("connect ok")
    sio.emit('message', {'data': 'test'})
    logging.info("emit ok")
    sio.wait()
except socketio.exceptions.ConnectionError:
    logging.info("error")