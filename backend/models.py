from sqlalchemy import Column, BigInteger, String, Double, DateTime, Index
from sqlalchemy.orm import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class HostDetail(Base):
    __tablename__ = "host_detail"
    hostid = Column(String(32), primary_key=True)
    hostname = Column(String(128), nullable=False)
    owner = Column(String(64), nullable=False)
    model = Column(String(64), nullable=False)
    location1 = Column(String(64), nullable=False)
    location2 = Column(String(64), nullable=False)


class ModDetail(Base):
    __tablename__ = "mod_detail"
    mod = Column(String(32), primary_key=True)
    type_ = Column("type", String(16), nullable=False)
    desc = Column(String(128), nullable=False)
    unit = Column(String(32), nullable=False)
    tag = Column(String(64), nullable=False)


class DiskTsar(Base):
    __tablename__ = "disk_tsar"
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    ts = Column(BigInteger, nullable=False)
    hostid = Column(String(32), nullable=False)
    type_ = Column("type", String(16), nullable=False)
    mod = Column(String(32), nullable=False)
    value = Column(Double, nullable=False)
    tag = Column(String(64), nullable=False)


class PrefTsar(Base):
    __tablename__ = "pref_tsar"
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    ts = Column(BigInteger, nullable=False)
    hostid = Column(String(32), nullable=False)
    type_ = Column("type", String(16), nullable=False)
    mod = Column(String(32), nullable=False)
    value = Column(Double, nullable=False)
    tag = Column(String(64), nullable=False)


Index("idx_disk_host_ts", DiskTsar.hostid, DiskTsar.ts)
Index("idx_disk_ts", DiskTsar.ts)
Index("idx_disk_mod", DiskTsar.mod)
Index("idx_disk_tag", DiskTsar.tag)

Index("idx_pref_host_ts", PrefTsar.hostid, PrefTsar.ts)
Index("idx_pref_ts", PrefTsar.ts)
Index("idx_pref_mod", PrefTsar.mod)
Index("idx_pref_tag", PrefTsar.tag)
