"""双色球数据库模块 - SQLAlchemy 数据模型和操作"""

from sqlalchemy import create_engine, Column, Integer, String, Date, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime, date
import os

Base = declarative_base()


class SSQ(Base):
    """双色球开奖记录表"""
    __tablename__ = 'ssq'

    id = Column(Integer, primary_key=True, autoincrement=True)
    issue = Column(String(20), unique=True, nullable=False)  # 期号
    date = Column(Date, nullable=False)  # 开奖日期

    # 红球 (01-33)
    red_1 = Column(Integer, nullable=False)
    red_2 = Column(Integer, nullable=False)
    red_3 = Column(Integer, nullable=False)
    red_4 = Column(Integer, nullable=False)
    red_5 = Column(Integer, nullable=False)
    red_6 = Column(Integer, nullable=False)

    # 蓝球 (01-16)
    blue = Column(Integer, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<SSQ(issue='{self.issue}', date={self.date}, red=[{self.red_1},{self.red_2},{self.red_3},{self.red_4},{self.red_5},{self.red_6}], blue={self.blue})>"

    def to_dict(self):
        return {
            'issue': self.issue,
            'date': self.date.isoformat(),
            'red': [self.red_1, self.red_2, self.red_3, self.red_4, self.red_5, self.red_6],
            'blue': self.blue
        }


class Database:
    """数据库操作类"""

    def __init__(self, db_path=None):
        if db_path is None:
            db_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'ssq.db')
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def get_session(self):
        return self.Session()

    def insert_ssq(self, issue, date, reds, blue):
        """插入一条开奖记录"""
        session = self.get_session()
        try:
            record = SSQ(
                issue=issue,
                date=date,
                red_1=reds[0],
                red_2=reds[1],
                red_3=reds[2],
                red_4=reds[3],
                red_5=reds[4],
                red_6=reds[5],
                blue=blue
            )
            session.add(record)
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def batch_insert(self, records):
        """批量插入开奖记录"""
        session = self.get_session()
        try:
            for record in records:
                session.merge(SSQ(**record))
            session.commit()
            return True
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_all(self, limit=None):
        """获取所有记录，按期号降序"""
        session = self.get_session()
        try:
            query = session.query(SSQ).order_by(SSQ.issue.desc())
            if limit:
                query = query.limit(limit)
            return query.all()
        finally:
            session.close()

    def get_latest(self, n=10):
        """获取最近N期记录"""
        return self.get_all(limit=n)

    def get_by_issue(self, issue):
        """根据期号查询"""
        session = self.get_session()
        try:
            return session.query(SSQ).filter(SSQ.issue == issue).first()
        finally:
            session.close()

    def get_last_issue(self):
        """获取数据库中最后一条记录的期号"""
        session = self.get_session()
        try:
            result = session.query(SSQ).order_by(SSQ.issue.desc()).first()
            return result.issue if result else None
        finally:
            session.close()

    def count(self):
        """获取记录总数"""
        session = self.get_session()
        try:
            return session.query(SSQ).count()
        finally:
            session.close()

    def to_dataframe(self, limit=None):
        """将数据转换为 pandas DataFrame"""
        import pandas as pd
        records = self.get_all(limit=limit)
        if not records:
            return pd.DataFrame()

        data = []
        for r in records:
            data.append({
                'issue': r.issue,
                'date': r.date,
                'red_1': r.red_1,
                'red_2': r.red_2,
                'red_3': r.red_3,
                'red_4': r.red_4,
                'red_5': r.red_5,
                'red_6': r.red_6,
                'blue': r.blue
            })

        df = pd.DataFrame(data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('issue', ascending=False).reset_index(drop=True)
        return df
