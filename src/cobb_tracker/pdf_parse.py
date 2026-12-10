"""
This module handles uploading downloading PDFs in Paperless-ngx

"""
import logging
import re

# Module-level logger for error handling  
logger = logging.getLogger(__name__)
import os
from pathlib import Path
import requests
from multiprocessing import Process, Semaphore, cpu_count
import numpy as np
import math
import time

from cobb_tracker import file_ops
from cobb_tracker.cobb_config import CobbConfig


class PaperlessOps:
    def __init__(self, config: CobbConfig):
        """
        Args:
            config(CobbConfig) Object that contains the user's
            configuration settings.
        """
        from multiprocessing import cpu_count
        self.SEMAPHORE = Semaphore(cpu_count())
        self.MINUTES_DIR = config.get_config("directories", "minutes_dir")

        #Paperless-ngx credentials provided by users
        paperless_creds = config.get_paperless_credentials()
        self.PAPERLESS_URL = paperless_creds["url"]
        self.PAPERLESS_TOKEN = paperless_creds["token"]
        self.HEADERS = {'Authorization': 'token {}'.format(self.PAPERLESS_TOKEN)}

        self.args = config.args
        self.doc_ops = file_ops.FileList(
            minutes_dir=config.get_config("directories", "minutes_dir")
        )
        self.config = config
        self.mins_and_checksums = {}

    def get_document_type(self, doc_type: str):
        doc_type_url = f"{self.PAPERLESS_URL}/api/document_types/"
        response = requests.get(doc_type_url, headers=self.HEADERS, params={"name__iexact": doc_type})
        if not response.ok:
            logging.error(f"Failed to fetch document type for {doc_type}: {response.status_code} {response.text}")
            return None
        
        data = response.json()
        if data.get("count", 0) > 0:
            return data["results"][0]["id"]
        return None
    def doc_exists(self, checksum: str):
        docs_url = f"{self.PAPERLESS_URL}/api/documents/"
        response = requests.get(docs_url, headers=self.HEADERS, params={"checksum__iexact": checksum})
        if not response.ok:
            logging.error(f"Failed to check if document exists for checksum {checksum}: {response.status_code}")
            return False
        
        data = response.json()
        return data.get("count", 0) > 0

    def get_tag(self, tag: str):
        tag_url = f"{self.PAPERLESS_URL}/api/tags/"
        response = requests.get(tag_url, headers=self.HEADERS, params={"name__iexact": tag})
        if not response.ok:
            logging.error(f"Failed to fetch tag for {tag}: {response.status_code}")
            return None
        
        data = response.json()
        if data.get("count", 0) == 0:
            return None
        return data["results"][0]["id"]

    def set_tag(self, tag: str):
        tag_url = f"{self.PAPERLESS_URL}/api/tags/"
        data = {
            "name": tag,
            "owner": 1
        }
        response = requests.post(tag_url, headers=self.HEADERS, data=data)
        if not response.ok:
            logging.error(f"Failed to set tag for {tag}: {response.status_code} {response.text}")
        return response.ok


    def pdf_to_paperless(self):
        all_minutes_files = np.array(self.doc_ops.minutes_files())
        doc_ops = file_ops.FileList(minutes_dir=self.MINUTES_DIR)

        all_minutes_files = np.array(doc_ops.minutes_files())
        if len(all_minutes_files) == 0:
            logging.error(f"There are no minutes files in {self.MINUTES_DIR}!")
            return

        batches = math.ceil(len(all_minutes_files) / 300)
        array_of_all_minutes_files = np.array_split(all_minutes_files, batches)

        for list_of_minutes_files in array_of_all_minutes_files:
            upload_processes = [
                Process(target=self.upload_to_paperless, args=(file,))
                for file in list_of_minutes_files
            ]
            for process in upload_processes:
                process.start()
            for process in upload_processes:
                process.join()

    def upload_to_paperless(self, minutes_file: str):
        """
            The PDFs are sent to paperless ngx. Provide the URL and the Token
        """
        with self.SEMAPHORE:
            checksum = str(self.doc_ops.get_checksum(Path(minutes_file)))
            if not self.doc_exists(checksum):
                post_document=f"{self.PAPERLESS_URL}/api/documents/post_document/"
                correspondents=f"{self.PAPERLESS_URL}/api/correspondents/"
                doc_types=f"{self.PAPERLESS_URL}/api/document_types/"
                file = str(minutes_file)
                file_name = (os.path.split(Path(file))[1])

                rel_doc_path = file.replace(
                    self.config.get_config("directories", "minutes_dir"), ""
                )
                municipality = (
                    os.path.normpath(rel_doc_path)
                    .split(os.path.sep)[1]
                    .replace("_", " ")
                )

                #Set correspondent to municipality
                muni_response = requests.get(correspondents, headers=self.HEADERS, params={"name__iexact": municipality})
                if not muni_response.ok:
                    logging.error(f"Failed to fetch correspondent for {municipality}: {muni_response.status_code}")
                    return
                
                muni_correspondent = muni_response.json()
                
                # If the correspondent (city) doesn't not exist, create it
                if muni_correspondent.get("count", 0) == 0:
                    data = {
                        "name": municipality
                    }
                    post_resp = requests.post(correspondents, headers=self.HEADERS, data=data)
                    if post_resp.ok:
                        time.sleep(0.5)
                        muni_response = requests.get(correspondents, headers=self.HEADERS, params={"name__iexact": municipality})
                        muni_correspondent = muni_response.json()
                    else:
                        logging.error(f"Failed to create correspondent for {municipality}: {post_resp.status_code}")
                        return
                
                if muni_correspondent.get("count", 0) > 0:
                    muni_corr_id = muni_correspondent["results"][0]["id"]
                else:
                    logging.error(f"Could not retrieve ID for correspondent {municipality}")
                    return
                    if response.ok:
                        time.sleep(0.5)
                        muni_correspondent = requests.get(correspondents, headers=self.HEADERS, params={"name__iexact": municipality}).json()
                
                if muni_correspondent.get("count", 0) > 0:
                    muni_corr_id = muni_correspondent["results"][0]["id"]
                else:
                    logging.error(f"Could not retrieve ID for correspondent {municipality}")
                    return

                #Get Committee/Body
                body = (
                    os.path.normpath(rel_doc_path)
                    .split(os.path.sep)[2]
                    .replace("_", " ")
                )
                if self.get_tag(body) is None:
                    self.set_tag(body)
                 
                #Set document type
                if "minutes" in os.path.split(Path(file))[1]:
                    doc_type = "Minutes"

                document_type_response = requests.get(doc_types, headers=self.HEADERS, params={"name__iexact": doc_type})
                if not document_type_response.ok:
                    logging.error(f"Failed to fetch document type for {doc_type}: {document_type_response.status_code}")
                    return

                document_type_data = document_type_response.json()

                # If the document type doesn't exist, create it.
                if document_type_data.get("count", 0) == 0:
                    data = {
                        "name": doc_type
                    }
                    post_resp = requests.post(doc_types, headers=self.HEADERS, data=data)
                    if post_resp.ok:
                        time.sleep(0.5)
                        document_type_data = requests.get(doc_types, headers=self.HEADERS, params={"name__iexact": doc_type}).json()
                    else:
                        logging.error(f"Failed to create document type for {doc_type}: {post_resp.status_code}")
                        return

                if document_type_data.get("count", 0) > 0:
                    doc_type_id = document_type_data["results"][0]["id"]
                else:
                    logging.error(f"Could not retrieve ID for document type {doc_type}")
                    return


                #Match for the YYYY-MM-DD at the start of the file name
                match = re.match(r"(\d{4}-\d{2}-\d{2})", file_name)

                #If a date is unknown it will set to epoch.
                try:
                    date = match.group(1)
                except AttributeError:
                    date = "1970-01-01"
                
                with open(minutes_file, "rb") as f:
                    files = {
                        "document": (os.path.basename(minutes_file), f, "application/pdf"),
                    }

                    data = {
                        "created": date,
                        "document_type": self.get_document_type(doc_type), 
                        "title": f"{body} minutes",
                        "tags": [self.get_tag(body)],
                        "correspondent": muni_corr_id,
                    }

                    post_document=f"{self.PAPERLESS_URL}/api/documents/post_document/"
                    time.sleep(1.5)
                    response = requests.post(post_document, headers=self.HEADERS, files=files, data=data, timeout=60)

                    if not response.ok:
                        logging.error(f"Failed to post document {minutes_file} to Paperless-ngx: \n {response.status_code} {response.text}")
