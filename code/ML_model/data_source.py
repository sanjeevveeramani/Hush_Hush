from abc import ABC, abstractmethod


class DataSource(ABC):
    def __init__(self):
        pass

    @abstractmethod
    def get_data():
        None

    # @abstractmethod
    # def save_data():
    #     None

    # @abstractmethod
    # def analyze_data():
    #     None