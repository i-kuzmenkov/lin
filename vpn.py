import asyncio
import socket
import ssl
import struct

SERVER_IP = '127.0.0.1'
SERVER_PORT = 8443
LOCAL_PORT = 1080
PASSWORD = b'my_secret_password_123'

async def pipe(reader, writer):
    try:
        while not reader.at_eof():
            data = await reader.read(4096)
            if not data:
                break
            writer.write(data)
            await writer.drain()
    except Exception:
        pass
    finally:
        writer.close()

async def handle_local_socks(local_reader, local_writer):
    try:
        ver, nmethods = struct.unpack('!BB', await local_reader.readexactly(2))
        await local_reader.readexactly(nmethods)
        local_writer.write(b'\x05\x00')
        await local_writer.drain()

        ver, cmd, _, atyp = struct.unpack('!BBBB', await local_reader.readexactly(4))
        if cmd != 1:
            local_writer.close()
            return

        if atyp == 1:
            target_host = socket.inet_ntoa(await local_reader.readexactly(4))
        elif atyp == 3:
            domain_len = struct.unpack('!B', await local_reader.readexactly(1))[0]
            target_host = (await local_reader.readexactly(domain_len)).decode('utf-8')
        else:
            local_writer.close()
            return

        target_port = struct.unpack('!H', await local_reader.readexactly(2))[0]

        ssl_ctx = ssl.create_default_context(cafile='cert.pem')
        ssl_ctx.check_hostname = False

        vpn_reader, vpn_writer = await asyncio.open_connection(SERVER_IP, SERVER_PORT, ssl=ssl_ctx)

        host_bytes = target_host.encode('utf-8')
        handshake = (
            struct.pack('!B', len(PASSWORD)) + PASSWORD +
            struct.pack('!B', len(host_bytes)) + host_bytes +
            struct.pack('!H', target_port)
        )
        vpn_writer.write(handshake)
        await vpn_writer.drain()

        status = await vpn_reader.readexactly(1)
        if status != b'\x00':
            vpn_writer.close()
            local_writer.close()
            return

        local_writer.write(b'\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00')
        await local_writer.drain()

        await asyncio.gather(
            pipe(local_reader, vpn_writer),
            pipe(vpn_reader, local_writer)
        )
    except Exception:
        local_writer.close()

async def main():
    server = await asyncio.start_server(handle_local_socks, '127.0.0.1', LOCAL_PORT)
    print(f'Локальный шлюз запущен на 127.0.0.1:{LOCAL_PORT}')
    async with server:
        await server.serve_forever()

if __name__ == '__main__':
    asyncio.run(main())
