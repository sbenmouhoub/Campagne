import logging
import datetime
import os
import sys
from tkinter import messagebox

def setup_logging():
    base_directory = os.path.dirname(os.path.abspath(sys.argv[0]))
    log_directory = os.path.join(base_directory, "logs")

    if not os.path.exists(log_directory):
        os.makedirs(log_directory)

    current_date_str = datetime.datetime.now().strftime("%Y%m%d")
    file_name = os.path.basename(sys.argv[0]).split(".")
    log_file_name = f"{file_name[0]}_{current_date_str}.log"

    log_file_path = os.path.join(log_directory, log_file_name)

    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%d/%m/%Y %H:%M:%S',
        filename=log_file_path,
        encoding="utf-8"
    )

def log_info(message:str):
    logging.info(f"{message}")

def log_error(message:str, deep_err_msg=None):
    if deep_err_msg is None:
        logging.error(f"{message}")
    else:
        logging.error(f"{message} {deep_err_msg}")

