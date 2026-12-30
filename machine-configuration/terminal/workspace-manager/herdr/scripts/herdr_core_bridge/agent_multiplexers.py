from .herdr_client import HerdrClient
from .rex_client import BLOCK_PREFIX, RexClient


class AgentMultiplexers:
    def __init__(self, herdr_binary, rex_binary):
        self.herdr = HerdrClient(herdr_binary)
        self.rex = RexClient(rex_binary)

    def owner_of(self, pane_id):
        return self.rex if pane_id.startswith(BLOCK_PREFIX) else self.herdr

    def list_agents(self):
        listings = [self.herdr.list_agents(), self.rex.list_agents()]
        answered = [listing for listing in listings if listing is not None]
        if not answered:
            return None
        return [agent for listing in answered for agent in listing]

    def read_pane(self, pane_id):
        return self.owner_of(pane_id).read_pane(pane_id)

    def send_keys(self, pane_id, keys):
        return self.owner_of(pane_id).send_keys(pane_id, keys)

    def send_text(self, pane_id, text):
        return self.owner_of(pane_id).send_text(pane_id, text)
