import asyncio
import Utils
import json
from CommonClient import CommonContext, server_loop, console_loop, gui_enabled, ClientCommandProcessor, logger


class CloneHeroContext(CommonContext):
    game = "Clone Hero"
    items_handling = 0b111
    command_processor = ClientCommandProcessor

    def __init__(self, server_address, password):
        super().__init__(server_address, password)
        self.mod_writer = None


    async def server_auth(self, password_requested: bool = False):
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.send_connect()


    def on_package(self, cmd: str, args: dict):
        if cmd == "Connected":
            slot_data = args.get("slot_data", {})
            logger.info(f"Connected. Loaded {len(slot_data.get('song_library', {}))} songs")
        elif cmd == "ReceivedItems":
            logger.info(f"Received {len(self.items_received)} items")


    def run_gui(self):
        from kivy.core.window import Window
        from kvui import GameManager

        Window.minimum_width = 640
        Window.minimum_height = 480

        class CloneHeroManager(GameManager):
            logging_pairs = [("Client", "Archipelago")]
            base_title = "Archipelago Clone Hero Client"

        self.ui = CloneHeroManager(self)
        self.ui_task = asyncio.create_task(self.ui.async_run(), name="UI")


    async def handle_mod_connection(self, reader, writer):
        self.mod_writer = writer
        logger.info(f"Connected to Clone Hero.")
        try:
            while self.mod_writer is not None:
                line = await reader.readline()
                if not line:
                    break

                decoded_line = line.decode("utf-8").strip()
                if not decoded_line: continue
                data = json.loads(decoded_line)
                logger.info(f"Received from mod: {data}")
                data_type = data.get("type")

                match data_type:
                    case "song_finished":
                        logger.info("Song finished!")
                        # TODO: Write method to handle determining check eligibility
                    case _:
                        logger.error("Error: Unknown message type received from mod")

        except Exception as e:
            logger.error(f"Mod socket error: {e}")# game closed or crashed
        finally:
            self.mod_writer = None
            logger.warning("Warning: Disconnected from Clone Hero.")

    async def send_to_mod(self, payload: dict)->None:
        if self.mod_writer:
            msg = json.dumps(payload) + "\n"
            self.mod_writer.write(msg.encode("utf-8"))
            await self.mod_writer.drain()


def launch(*args):
    async def main(args):
        ctx = CloneHeroContext(args.connect, args.password)
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="Server")
        ctx.tcp_server = await asyncio.start_server(ctx.handle_mod_connection, "127.0.0.1", 38281)
        if gui_enabled:
            ctx.run_gui()
        ctx.cli_task = asyncio.create_task(console_loop(ctx), name="Console")
        await ctx.exit_event.wait()
        ctx.tcp_server.close()
        await ctx.tcp_server.wait_closed()
        await ctx.shutdown()

    import colorama
    from CommonClient import get_base_parser
    parser = get_base_parser()
    p_args = parser.parse_args(args)
    colorama.just_fix_windows_console()
    asyncio.run(main(p_args))
    colorama.deinit()

