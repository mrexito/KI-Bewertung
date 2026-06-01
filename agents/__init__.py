"""
Agenten-Paket: Alle 6 Spezialagenten + Basis-Klasse.
"""

from agents.basis import BasisAgent, ANTWORT_FORMAT_INSTRUKTION
from agents.agent_a_grammatik import GrammatikAgent
from agents.agent_b_stil import StilAgent
from agents.agent_c_struktur import StrukturAgent
from agents.agent_d_inhalt import InhaltsAgent
from agents.agent_e_zitation import ZitationsAgent
from agents.agent_f_layout import LayoutAgent

ALLE_AGENTEN = [
    GrammatikAgent,
    StilAgent,
    StrukturAgent,
    InhaltsAgent,
    ZitationsAgent,
    LayoutAgent,
]

__all__ = [
    "BasisAgent",
    "GrammatikAgent",
    "StilAgent",
    "StrukturAgent",
    "InhaltsAgent",
    "ZitationsAgent",
    "LayoutAgent",
    "ALLE_AGENTEN",
]
