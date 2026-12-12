"""Structured, non-scrupulous Examination of Conscience for the Sacrament of Penance."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Commandment:
    """One of the Ten Commandments with gentle examination questions."""

    number: int
    title: str
    questions: tuple[str, ...]


@dataclass(frozen=True)
class ExaminationOfConscience:
    """A complete guide for preparing and celebrating Confession."""

    title: str
    pastoral_note: str
    how_to: str
    commandments: tuple[Commandment, ...]
    act_of_contrition: str
    confessional_guide: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


_EXAMINATION = ExaminationOfConscience(
    title="Examination of Conscience",
    pastoral_note=(
        "This is a mirror of mercy, not a courtroom. Mortal sin requires grave matter, "
        "full knowledge, and deliberate consent (CCC §1857). If you are unsure, say it simply "
        "to the priest. If you struggle with scrupulosity, do not multiply doubts: bring the "
        "few things you noticed, trust the confessor, and let what is forgiven stay forgiven."
    ),
    how_to=(
        "Find a quiet place and ask the Holy Spirit for light. Read each commandment slowly. "
        "Notice actions, habits, and omissions without condemning yourself. You do not need to "
        "confess every imperfection: notice the one or two things God is inviting you to bring, "
        "and take them to Confession with peace."
    ),
    commandments=(
        Commandment(
            number=1,
            title="I am the Lord your God; you shall not have other gods before me.",
            questions=(
                "Have I put anything before God: money, success, comfort, or my phone?",
                "Have I neglected daily prayer or Sunday Mass without a serious reason?",
                "Have I dabbled in superstition, the occult, or treated horoscopes as if they had power over me?",
                "Have I been ungrateful for what God has given me?",
            ),
        ),
        Commandment(
            number=2,
            title="You shall not take the name of the Lord your God in vain.",
            questions=(
                "Have I used God's name carelessly, in anger, or as a joke?",
                "Have I made promises to God or to others and broken them?",
                "Have I spoken of sacred things with contempt or mockery?",
                "Have I kept my oaths and serious commitments?",
            ),
        ),
        Commandment(
            number=3,
            title="Remember to keep holy the Lord's Day.",
            questions=(
                "Have I missed Mass on Sunday or a holy day of obligation through my own choice?",
                "Have I given God any time, or filled every hour with work and screens?",
                "Have I treated the day as rest for my body and my family?",
                "Have I been late or distracted during Mass?",
            ),
        ),
        Commandment(
            number=4,
            title="Honor your father and mother.",
            questions=(
                "Have I spoken to my parents with respect, or ignored them in need?",
                "Have I been patient with my family, or taken them for granted?",
                "If I am a parent, have I cared for my children's faith and wellbeing?",
                "Have I treated those in authority with contempt rather than honest, just criticism?",
            ),
        ),
        Commandment(
            number=5,
            title="You shall not kill.",
            questions=(
                "Have I nursed anger, hatred, or a desire for revenge?",
                "Have I hurt someone with my words, gossip, or a cold heart?",
                "Have I refused to forgive, or refused to ask forgiveness?",
                "Have I cared for my own health, or endangered others by recklessness?",
                "Have I cared for the unborn, the sick, the elderly, and the poor?",
            ),
        ),
        Commandment(
            number=6,
            title="You shall not commit adultery.",
            questions=(
                "Have I been unfaithful in my thoughts, words, or actions?",
                "Have I used another person selfishly, or treated them as an object?",
                "Have I viewed pornography or indulged in lustful fantasy?",
                "Have I kept the promises I made to my spouse or to chastity according to my state in life?",
            ),
        ),
        Commandment(
            number=7,
            title="You shall not steal.",
            questions=(
                "Have I taken what is not mine, or kept what I should return?",
                "Have I been honest at work, or slacked while being paid?",
                "Have I wasted resources or been careless about the needs of the poor?",
                "Have I been generous with what God has entrusted to me?",
            ),
        ),
        Commandment(
            number=8,
            title="You shall not bear false witness.",
            questions=(
                "Have I lied, or twisted the truth to protect myself?",
                "Have I gossiped or damaged someone's reputation?",
                "Have I judged others without knowing their heart?",
                "Have I been truthful in my work and in my dealings with people?",
            ),
        ),
        Commandment(
            number=9,
            title="You shall not covet your neighbor's wife.",
            questions=(
                "Have I entertained fantasies about someone who is not mine to love?",
                "Have I let envy of others' relationships eat at my peace?",
                "Have I been grateful for the people God has placed in my life?",
                "Have I protected children and the vulnerable from exploitation?",
            ),
        ),
        Commandment(
            number=10,
            title="You shall not covet your neighbor's goods.",
            questions=(
                "Have I been envious of others' possessions or success?",
                "Have I let greed or comparison rob me of gratitude?",
                "Have I trusted God with what I have?",
                "Have I shared what I have with those in need?",
            ),
        ),
    ),
    act_of_contrition=(
        "O my God, I am heartily sorry for having offended you, and I detest all my sins "
        "because of your just punishments, but most of all because they offend you, my God, "
        "who are all-good and deserving of all my love. I firmly resolve, with the help of "
        "your grace, to sin no more and to avoid the near occasions of sin. Amen."
    ),
    confessional_guide=(
        "Before you go: bring your list, or just the one or two things you noticed. You do not need to be eloquent.",
        "In line: pray quietly. It is normal to feel nervous. You are going to meet mercy, not a judge who wants to trap you.",
        "When you sit down: 'Bless me, Father, for I have sinned. It has been [weeks/months] since my last confession. These are my sins: ...'",
        "If you are unsure: 'I am not sure how to say this, but...' is enough. The priest will help you.",
        "Listen to his advice and accept the penance. You can pray the Act of Contrition, or simply: 'Lord Jesus, have mercy on me, a sinner.'",
        "After absolution: thank God, do your penance, and let it go. Do not re-examine what has already been forgiven.",
    ),
)


def examination_of_conscience() -> ExaminationOfConscience:
    """Return the Ten Commandments examination and Confession walkthrough."""
    return _EXAMINATION
