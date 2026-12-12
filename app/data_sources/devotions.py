"""Offline Catholic devotions: the Stations of the Cross and the Divine Mercy Chaplet."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Station:
    """One station of the Cross with Scripture, meditation, and a short prayer."""

    number: int
    title: str
    scripture: str
    meditation: str
    prayer: str


@dataclass(frozen=True)
class WayOfCross:
    """The complete Way of the Cross devotion."""

    title: str
    opening: str
    stations: tuple[Station, ...]
    closing: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class ChapletDecade:
    """One decade of the Divine Mercy Chaplet, contemplated through a Passion mystery."""

    number: int
    mystery: str
    meditation: str


@dataclass(frozen=True)
class DivineMercyChaplet:
    """The Divine Mercy Chaplet as given to St. Faustina."""

    title: str
    opening: str
    decade_invocation: str
    short_invocation: str
    decades: tuple[ChapletDecade, ...]
    closing: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


_WAY_OF_THE_CROSS = WayOfCross(
    title="The Way of the Cross",
    opening=(
        "Lord Jesus Christ, you invite us to walk with you. As we follow your path "
        "to Calvary, give us the grace to see our own cross in yours, and to love as you loved."
    ),
    stations=(
        Station(
            number=1,
            title="Jesus is condemned to death",
            scripture="Mark 15:15; John 19:16",
            meditation=(
                "The crowd chooses Barabbas, and the Innocent One is handed over. "
                "How easily we condemn others, and how quickly we defend ourselves, "
                "yet Jesus accepts the sentence without a word."
            ),
            prayer="Jesus, when I am blamed unjustly, teach me your patience. When I blame others, give me honesty and mercy.",
        ),
        Station(
            number=2,
            title="Jesus takes up his cross",
            scripture="John 19:17",
            meditation=(
                "The cross is laid on his shoulders, not forced from outside alone but embraced "
                "from within. He receives what the Father permits, and transforms it into love."
            ),
            prayer="Jesus, help me to receive the cross of this day from your hand rather than resent it.",
        ),
        Station(
            number=3,
            title="Jesus falls the first time",
            scripture="Isaiah 53:4-6",
            meditation=(
                "The weight crushes him to the ground. Our Lord, who is God, does not hide his weakness. "
                "He shows us that falling is not the end of faithfulness."
            ),
            prayer="Jesus, when I fall, keep me from despair. Lift me up to begin again with humility.",
        ),
        Station(
            number=4,
            title="Jesus meets his mother",
            scripture="Luke 2:34-35",
            meditation=(
                "Mary's eyes meet the eyes of her suffering Son. No words are needed. "
                "The sword foretold at his presentation now pierces her heart."
            ),
            prayer="Mary, mother of the Church, stay near me when I suffer and help me to trust like you.",
        ),
        Station(
            number=5,
            title="Simon of Cyrene helps Jesus carry the cross",
            scripture="Mark 15:21",
            meditation=(
                "A passer-by is pressed into service and ends up carrying the cross with Christ. "
                "What begins as an interruption becomes a share in redemption."
            ),
            prayer="Jesus, make me willing to be interrupted by the needs of others, and to see you in them.",
        ),
        Station(
            number=6,
            title="Veronica wipes the face of Jesus",
            scripture="Psalm 27:8",
            meditation=(
                "A woman steps out of the crowd with a cloth and a brave heart. "
                "She looks for his face, and she finds it beneath blood and dust."
            ),
            prayer="Jesus, give me courage to approach those who suffer, and let me recognize your face in them.",
        ),
        Station(
            number=7,
            title="Jesus falls the second time",
            scripture="Psalm 38:6-8",
            meditation=(
                "Again the ground rises to meet him. The second fall is a reminder that "
                "endurance is not a single heroic moment but a long, faithful repetition."
            ),
            prayer="Jesus, when the same struggle returns, give me perseverance and keep me gentle with myself.",
        ),
        Station(
            number=8,
            title="Jesus meets the women of Jerusalem",
            scripture="Luke 23:27-31",
            meditation=(
                "Even on the way to death, he turns toward others. He does not ask for pity "
                "but invites them to weep for what truly matters."
            ),
            prayer="Jesus, turn my attention outward in my own pain, and give me tears that lead to conversion.",
        ),
        Station(
            number=9,
            title="Jesus falls the third time",
            scripture="Lamentations 3:54-58",
            meditation=(
                "The last fall is the deepest. He is close to the ground, close to the earth "
                "he came to save, and he still chooses to rise for love of us."
            ),
            prayer="Jesus, when I feel completely spent, be my strength. Let your faithfulness carry me.",
        ),
        Station(
            number=10,
            title="Jesus is stripped of his garments",
            scripture="John 19:23-24",
            meditation=(
                "Everything is taken: clothing, dignity, control. He stands before us "
                "with nothing to hide, and in that nakedness he reveals love without conditions."
            ),
            prayer="Jesus, strip from me whatever is false, and clothe me in humility and honesty.",
        ),
        Station(
            number=11,
            title="Jesus is nailed to the cross",
            scripture="Luke 23:33-34",
            meditation=(
                "The nails are driven, and the first words from the cross are forgiveness: "
                "'Father, forgive them, for they know not what they do.'"
            ),
            prayer="Jesus, crucified for me, give me your heart of forgiveness, especially toward those who hurt me.",
        ),
        Station(
            number=12,
            title="Jesus dies on the cross",
            scripture="John 19:28-30",
            meditation=(
                "'It is finished.' He gives his spirit into the hands of the Father. "
                "Death is not the last word, but the door through which mercy enters the world."
            ),
            prayer="Jesus, Lamb of God, by your death you have conquered death. Receive me when my last hour comes.",
        ),
        Station(
            number=13,
            title="Jesus is taken down from the cross",
            scripture="Mark 15:42-46",
            meditation=(
                "Mary holds the body of her Son. It is the pietà: grief held in love, "
                "silence held in faith, waiting held in hope."
            ),
            prayer="Mary, teach me to hold what I have lost with open hands and a faithful heart.",
        ),
        Station(
            number=14,
            title="Jesus is laid in the tomb",
            scripture="John 19:41-42",
            meditation=(
                "A stone is rolled across the entrance. Everything looks finished. "
                "But God works in the dark and quiet, preparing what no eye has yet seen."
            ),
            prayer="Lord, when I do not understand what you are doing, give me the grace to wait in hope.",
        ),
    ),
    closing=(
        "Lord Jesus, you have walked the way of sorrow before us. As we leave these stations, "
        "plant your passion in our hearts. Let us not rush past suffering, our own or others', "
        "but carry it with you toward the resurrection. Amen."
    ),
)


_DIVINE_MERCY_CHAPLET = DivineMercyChaplet(
    title="The Divine Mercy Chaplet",
    opening=(
        "You expired, Jesus, but the source of life gushed forth for souls, and the ocean of "
        "mercy opened up for the whole world. O Fount of Life, unfathomable Divine Mercy, "
        "envelop the whole world and empty Yourself out upon us.\n\n"
        "O Blood and Water, which gushed forth from the Heart of Jesus as a fountain of mercy "
        "for us, I trust in You!\n\n"
        "Begin with the Our Father, the Hail Mary, and the Apostles' Creed."
    ),
    decade_invocation=(
        "Eternal Father, I offer you the Body and Blood, Soul and Divinity of Your dearly "
        "beloved Son, Our Lord Jesus Christ, in atonement for our sins and those of the whole "
        "world."
    ),
    short_invocation=(
        "For the sake of His sorrowful Passion, have mercy on us and on the whole world."
    ),
    decades=(
        ChapletDecade(
            number=1,
            mystery="The agony in the garden",
            meditation=(
                "He prays in the dark while his friends sleep. Sweat falls like blood, "
                "and he chooses the Father's will for our sake."
            ),
        ),
        ChapletDecade(
            number=2,
            mystery="The scourging at the pillar",
            meditation=(
                "By his wounds we are healed. He endures what we cannot see, taking into "
                "himself the violence of the world."
            ),
        ),
        ChapletDecade(
            number=3,
            mystery="The crowning with thorns",
            meditation=(
                "The King of kings is mocked with a crown of thorns. He answers contempt "
                "with patience and offers us a gentler kingship."
            ),
        ),
        ChapletDecade(
            number=4,
            mystery="The carrying of the cross",
            meditation=(
                "He walks the road of sorrow for us, one step at a time, not escaping "
                "the weight but carrying it in love."
            ),
        ),
        ChapletDecade(
            number=5,
            mystery="The crucifixion and death",
            meditation=(
                "From his pierced Heart, mercy pours out on the whole world. "
                "In his final surrender, our hope is born."
            ),
        ),
    ),
    closing=(
        "Holy God, Holy Mighty One, Holy Immortal One, have mercy on us and on the whole "
        "world. (three times)\n\n"
        "Eternal God, in whom mercy is endless and the treasury of compassion inexhaustible, "
        "look kindly upon us and increase Your mercy in us, that in difficult moments we might "
        "not despair nor become despondent, but with great confidence submit ourselves to Your "
        "holy will, which is Love and Mercy itself.\n\n"
        "Jesus, I trust in You."
    ),
)


def way_of_the_cross() -> WayOfCross:
    """Return the complete Stations of the Cross devotion."""
    return _WAY_OF_THE_CROSS


def divine_mercy_chaplet() -> DivineMercyChaplet:
    """Return the complete Divine Mercy Chaplet."""
    return _DIVINE_MERCY_CHAPLET
