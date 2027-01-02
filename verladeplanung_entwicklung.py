"""
BVX Auswertung + Verladeplanung - Streamlit Version v123

Installation:
    pip install streamlit pandas plotly openpyxl reportlab pillow

Ausführen:
    streamlit run bvx_auswertung_streamlit_verladung_varianteA_pdf_logo_ansichten_v3.py

Hinweis:
    Hauptausgabe ist der A3-PDF-Pritschenplan.
    Excel bleibt als Begleitdatei mit den kleinen BSD-/Pritschenzetteln erhalten.
    Die Transportabmessungen sind Beispiel-/Stammdaten und müssen intern geprüft und angepasst werden.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import re
import math
import io
import base64
import copy
import itertools
import time
import json
import hashlib
from compaction_runtime import compaction_budget, with_compaction_budget
from transverse_loading_supports import transverse_support_rows
from pdf_bundle_display import expand_bundle_display_rows, bundle_spacer_pdf_note, member_contact_faces
from bundle_contact_check import centered_bundle_contact_issues
from loading_diagnostics import (
    traced_loading_run, make_snapshot, render_diagnostic_download, support_diagnostic_table, trace_event,
)
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Tuple
from collections import Counter
from datetime import datetime
try:
    from zoneinfo import ZoneInfo
except Exception:
    ZoneInfo = None


BUNDLE_LAYOUT_REVISION = "2027-01-02.2"
WIDE_LAYOUT_REVISION = "2027-01-02.7"
from loading_load_resultant import resultant_issues, candidate_resultant_ok

DEFAULT_LOGO_B64 = '''/9j/4AAQSkZJRgABAQEBLAEsAAD/4QBWRXhpZgAATU0AKgAAAAgABAEaAAUAAAABAAAAPgEbAAUAAAABAAAARgEoAAMAAAABAAIAAAITAAMAAAABAAEAAAAAAAAAAAEsAAAAAQAAASwAAAAB/+0ALFBob3Rvc2hvcCAzLjAAOEJJTQQEAAAAAAAPHAFaAAMbJUccAQAAAgAEAP/hDIFodHRwOi8vbnMuYWRvYmUuY29tL3hhcC8xLjAvADw/eHBhY2tldCBiZWdpbj0n77u/JyBpZD0nVzVNME1wQ2VoaUh6cmVTek5UY3prYzlkJz8+Cjx4OnhtcG1ldGEgeG1sbnM6eD0nYWRvYmU6bnM6bWV0YS8nIHg6eG1wdGs9J0ltYWdlOjpFeGlmVG9vbCAxMC4xMCc+CjxyZGY6UkRGIHhtbG5zOnJkZj0naHR0cDovL3d3dy53My5vcmcvMTk5OS8wMi8yMi1yZGYtc3ludGF4LW5zIyc+CgogPHJkZjpEZXNjcmlwdGlvbiByZGY6YWJvdXQ9JycKICB4bWxuczp0aWZmPSdodHRwOi8vbnMuYWRvYmUuY29tL3RpZmYvMS4wLyc+CiAgPHRpZmY6UmVzb2x1dGlvblVuaXQ+MjwvdGlmZjpSZXNvbHV0aW9uVW5pdD4KICA8dGlmZjpYUmVzb2x1dGlvbj4zMDAvMTwvdGlmZjpYUmVzb2x1dGlvbj4KICA8dGlmZjpZUmVzb2x1dGlvbj4zMDAvMTwvdGlmZjpZUmVzb2x1dGlvbj4KIDwvcmRmOkRlc2NyaXB0aW9uPgoKIDxyZGY6RGVzY3JpcHRpb24gcmRmOmFib3V0PScnCiAgeG1sbnM6eG1wTU09J2h0dHA6Ly9ucy5hZG9iZS5jb20veGFwLzEuMC9tbS8nPgogIDx4bXBNTTpEb2N1bWVudElEPmFkb2JlOmRvY2lkOnN0b2NrOjc5MDJhZWNhLWMyZWYtNDY1My1hNTBhLWMxM2NmYzRiYmE4MjwveG1wTU06RG9jdW1lbnRJRD4KICA8eG1wTU06SW5zdGFuY2VJRD54bXAuaWlkOjY5ZGNlMzk1LTZhYWYtNGI0Zi1iNTg2LWE2NTVhMDgzOTI0MDwveG1wTU06SW5zdGFuY2VJRD4KIDwvcmRmOkRlc2NyaXB0aW9uPgo8L3JkZjpSREY+CjwveDp4bXBtZXRhPgogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIAogICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgCiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAKICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIAo8P3hwYWNrZXQgZW5kPSd3Jz8+/9sAQwAFAwQEBAMFBAQEBQUFBgcMCAcHBwcPCwsJDBEPEhIRDxERExYcFxMUGhURERghGBodHR8fHxMXIiQiHiQcHh8e/9sAQwEFBQUHBgcOCAgOHhQRFB4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4e/8AAEQgBaAFxAwERAAIRAQMRAf/EAB0AAQACAgMBAQAAAAAAAAAAAAAHCAUGAwQJAgH/xABEEAABAwMCAwUFBQcCBAYDAAABAAIDBAURBgcSIUEIEzFRYSIycYGRFEJSYqEVIzNygpKiFrEkQ1PBFyU0c5OywuHw/8QAGAEBAQEBAQAAAAAAAAAAAAAAAAMCAQT/xAAgEQEBAQEAAwEBAQEBAQAAAAAAAQIREiExQVEiAzJx/9oADAMBAAIRAxEAPwC5aAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAg4qiop6dvFPNHE3ze4NH6oPymq6Wpyaephmx/03h3+yDmQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQaNuxujpjbm3Nlu87p6+ZpNNb4CDNL6+TW5+8eXlk8l2Trl1Iqfr/ALQO4Op5pI6Gv/09QE+zBbziTH5pT7RP8vCPRUmZEru1FldWVdfM6auq6irlccl88rpHH5uJXWXHTTTU0gkppZIHjmHRPLCPmEEj6G3x3F0pLG2O+S3ajbjNJciZmkeQefbb8j8ly5lamrFq9m96NM7isFEzNrvjWcT7fO8EvA8XRO++Po4dR1WLnik1Kk5ZaEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQR7vtuXRbbaSNZwsqLtV8UVupXHk9+Ob3fkbkE+eQOq7J1nV4obqC8XPUF5qbxea2Wtr6p/HNNIebj0A8gPAAcgOQVUbeuggICAg5aOpqKOrhq6SeWnqIHiSKWJxa+Nw5hzSOYIQXd7NW7bdwLI+1Xl7Gajt8YM+AGiqi8BM0dDnAcB4Eg+BGJ6nFs66mFZaEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEHzNIyKJ8sj2sYwFznOOAAPElB5673a4n1/uFX3rvHGgjcae3RnwZA0nhOPNxy4/zeirJyIava0hdcEBAQEBBm9CamuGj9W27UlscftFFKHlmcCVh5PjPo5uR9D0SzrsvK9GdO3aiv1hob1bpO9pK6nZPC7za4ZGfXofVRXl676AgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICCLu1JqR+m9m7s6CQx1Ny4bfCQeY733z/YHrWZ7Z1eRQ34DAVERAQEBAQEBBcrsU6kfdNuKzT88hdLZqstjBPhDLl7R8nd4FPc9q4vpPKy2ICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgrD27rkRTaVs7XHD5Kiqe3+UNY3/AO7lvCf/AEVaW0xAQEBAQEBBPvYguRptybrbC4hlbay/Hm6KRuP0e5Z38bx9XGU1RAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEFQ+3Q9x1zp6M+622SEfEy8/9gqY+Jb+q8LTAgICAgICAgl7sgPc3fG3geD6Kqa74cAP/AGCzr43j6vKpqiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIKo9u2icy96VuOPZkpqmDPq1zHf/AJFbwntWpbTEBAQEBAQEE2di+idU7xvqQMtpLXPIT5cTmMH+5Wd/G8fV11NUQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBBBXbVsTrjtdTXiJhc+017JHkdI5AY3f5Fi1j6xuelMVRIQEBAQEBAQWl7Ctic2m1JqWRhDZHxUMLvPhBkf+rmfRY3VMLPLCggICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICDEazsVLqfSl00/Wj9xcKV8DjjPDxDAcPUHB+SRyzrzfvlrrbJea2z3KIxVlFO+Cdp6PacH5HxHoQrIV00BAQEBAQfTGve9rI2Oe9xDWtaMlxPIAepKD0N2S0j/AKI20tFhka0VbIu+rCOs8h4n/Qnh+DQpW9q+ZyN0XHRAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBBUftu6atFv1HaNSUsrYrhdGPiqqcD+IIg3hm9DhwYfP2fIqmKnuK6LSYgICAgIJi7IumrRqHdZs10la51pp/t1NTOHKaUODQ4+jOIOx548is6vpvE7V4VNUQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEFbO27pC419ttOsKKN81NbWPp61rRnumPc0tk+HEME9MhbxU9z9VPW0xAQEBAQWH7FGkLjU6uq9ZyRvittHTyUkTyMCaZ/DxAeYa0cz5kDzWd38UxP1bxTUEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEDI80BAQEBAQEGEvertK2RzmXjUdot72+LKisjY76E5TjnYwjN2ts3ycA1zYM+tawfqu8p5Rn7TqfTd3x+yr/aq8npT1kch+gK5w6x+42o9K2LSlwl1TXUkdDJTvjkhkeC6cOaQWNZ4uJzjAXZ0tjzj5fdBA6AnmAqoCAgICAgvp2b9RaUuG1VhttjraVk9FRsiq6QyASxzAfvC5vj7TiXcXgcqep7WzZxvt1v9jtTeK6Xm3ULfOpqmR//AGIWWutcm3Y21hfwP1zp/i9K1h/2K7yueUZSz650ZeHiO16qslZI44DIa6Nzj8s5TlOxsOVx0QEBAQEDI80BAQEBAQEBAQEBAQEBAQEBAQda619Ha7bUXG4VMdLSU0bpZppHYaxjRkklBUndLtM6guVbLRaFY2025pLW1ksQfUzD8Qa7LYwegwT8PBUmf6ld/wARizdnc2Oo78a5vvHnOHVGW/2kcP6LvI55VKu2PaevVFVRUWvKWO5UTiGmvpYgyeL1cwey8fDhPx8Fy4/jU3/VrLLdLferVTXW1VkNZRVUYkhnidlr2nqD/wD2FNR3EBBqe6Ov7Bt5p512vk5LnkspaWPBlqX491o9OrjyA8ei7J1y3im25e+GutazyxC4yWW1uJDaGgkLMt/PIMOefoPRUmZErq1GJALy8jLjzLj4n5rrJk+aD8AaHcQaA7zA5oPpxLncTiXO8ycn6oPxAQEBAQEAcnBw5OHgR4j5oDwHu4ngOd5u5lAQfhDScloJ9Qg3zbzdvXOh54xa7zNU0LT7VBWuM0Dh5AE5Z8WkfNcslamrFx9mN1rDuVanvo/+CutM0Gst8jwXx55cbT99hP3ungQCp2cUmupBXGhB8VE0NNBJUVErIYY2l8kj3BrWNAySSeQAHVBWHdntOyR1U1r29poZGMJa661TOJrz5xR9R+Z3j+HqtzP9Tu/4hWs3c3OrKk1EmuL01xOcQzCJg/paAP0WvGM+Vbxt12kta2Ksih1O5uorbkCTja2OpYPNrwAHH0cOfmFy5js3VvdIaitGq9PUl+sdU2poapnFG8DBB8C1w6OByCD4EKdnFJessjogICAgICAgICAgICAgIK6duDU1RQ6Xs+lqWUsbdJnz1QB96KLh4Wn0L3A/0reIxutM7Oey9jv+mzrnXUn/AJQXO+y0zpu6jexhw6WV+QeHIIAyPDJ6Bd1r8jmc/tS/LtLsnrO0zU9iobKTGOEVdlqm95CehJY4g/BwIKz2xrxlVN3d29u+3Oqn2e4nv6aUGSirGtw2ojz446OHg5vQ46ELcvUrONz7Mm7EmhtQNsV5qXf6buEuHlx5Ucx5CUeTTyDh8HdDnmp1rOuLuscHNDmkEEZBBU1XUvdyo7NZ6u7XGdsFHRwvnnkd4NY0ZJ+gQeem6+uLluBrKqv9e57IiTHRUxORTQA+ywevVx6kn0VpOIW9atBFLPPHBBFJLLI4NZHG0uc9x8AAOZPoEcSjpzs/bo3mmZU/sOG2RP5t/aFS2J/9g4nD5gLnlGpmshcezXuhSxl8NLaK0j7sFeA4/wB7Wj9VzyjvhUZar0zf9KXMW3UdpqbZVuZ3jY5gPbbkjiaQSCMgjIPRal6zZxiEcEBAQEBAQEHesNnut+usNqstvqLhXTZ7uCBvE92Bk/IDmUPqUbV2cN0q6Nr5rbbreCM4qq5vF9GByz5Rrwr4vfZ03RtsD5orXQ3JrBkto6xrn/Jrw3PyXfKHhUWXOgrrZXy0Fyo6ijq4XcMsE8ZY9h9WnmF1l3dH6iuulNSUV/stQYK2kk4mHPsvH3mOHVrhyI//AEnOuy8eh23uqaDWejrdqS3coayIOMZOXRPHJ7D6tcCPkpWcWl7GfXHVRu1tuxJdrjPoHT9URbaV/DdJo3f+olB/g5/A0+95u5eDedMz9T3r8QnoLSl41rqil09ZIRJVVBy57vchYPekeejR+pwBzIWreMSdW/sWym0miLBHJqaC3VsuAJrheJmtY52OYa1xDGDyA5+ZKn5WqeMjQ97tkdI1Wi6rWu2r6draON089NSVHfU1RE3m8xnJ4XNGTgHBwRgFdmvfK5rM52Md2HdTzw6ivGkZZS6lqaf7fA0nk2Rha1+P5mub/am4Yv4tmsKCAgICAgICAgICAgICAgrB26rLUOj01qKNjnU8TpqOZwHJjncL2fXhePkt4T3G89m6bTes9k7HbKylpa51ld3FTSTND2slaXcDnMPIgtcHAkEZ8OYXNeq1n3Gp9oOG0bb7i6L1bpGmp7XdaqsMFdTUjRGysp8sB42N5H3uHOPEjqAu59xnXq9iVN9tAQbhaBqrW1jBc6fNRbpnfcmA5NJ/C4eyfjnoFmXla1Ox5+zxSwTSQTxOiljcWSRvGC1wOC0jzByFVFbfsibpi8Wxmg77U5uVFHm3SyO51EDR/DyfFzB9W/ylY1P1XGvx2+2vql9s0FQ6appOGW81OZgDz7iLDiPgXlg+RXMT2bvpT2CKWeeOCCN8ssjwyNjBlz3E4AA6kk4VEl5ez5s/btAWaG53OniqdT1MeZ5yA4UwI/hR+WPAuHNxz0wFPV6tnPEtrLTB651TZ9G6Zq7/AHypEFJTt8BzfK8+7GwdXE8gP+wK7J1y3jz53G1bcdb6wrtSXP2Zal2I4QctgiHJkY9AOvUknqqycRt7WvI4ICAgICAgIO/p6719gvlFerXOYK6imbNBJ5OHmOoPMEdQSEHoFtDr+07iaShvNvc2KpZiOtpC7LqaXHNp82nxaeo9cgSs4vL2NyXHWg7zbX2PcewPp6uOOmu0LD9huDW+3E7o134mE+LT8RgrsvGdTqhGoLTcLDe62zXWnNPXUUzoZ4z0cPI9QeRB6ggqqN9LHdhvVL21N80bPITG5ouNK0nwOQyUD6xn6rG5+qYv4krtNbnt0FpI2+1zgahujHMpMHnTx+Dpz8PBvm74FczOta1xRlziSXOcSfEknJ9SSqIrwdlbbtujdCMu9wp+C93ljZ5+Ie1DD4xxenI8R9TjoFPV7Vszkanp79nbidqbUtJq6OKuptOwuitFuqPahBa5rXycB5OPPi5/iH4Rjt9Rz7r2lDch2ldA7e6kvUVBRW5tRRvidHAwRtqZnNc2NvAMAuJdjOM48eQ5Znuu31FdexFY6mq3Gr7zwO+y222mFz8cjJK5oa3+1jit7vpjE9rkqaogICAgICAgICAgICAgIMRrHTlp1ZpyssF7phUUNWzhe3OHNPiHNPRwOCD5hJeOWdVeq9hd1tE6gkrtu7+2eJ/stmiqxSzlmeTZGu9h31I64Cp5S/WPGz42fbPY3V1fral1nuteft9RSSNkhpDUGd73sOWcbscLWNPPgb4ny555dT5HZm97VkVhtTftibfGw6uZrG3QYtt5fip4RyiqgOZ9OMDi+Id5qmb+Jbn6g2119Za7lTXK3VMlLWUsrZYJozh0bwcghaYS/rmtuO+Vvt98tUrJdTWih+z11iaMPmYHFxqKb/qA59pnvNwMZ5ZzP8t3/Tk7IOjxfN1JLnX07u409H37mSMIxUuJbGCD4EYe7B6tCavoxPa6/gFNVpW6G52lNvbeZr1XNfWubmCggIdUTHphv3R+Z2AuyWuWyKT7ubl6g3Ivgrbq8U9FASKOgicTHAD1/M89XH4DA5KknEbetJXXBB2ZqCtht1PcZaWWOjqZHxwTObhsrmY4w09ccQz6nCDrINt20261TuFcZqTTlHG9lOAaipnfwQw58AXYJJPPAAJ5LlvHZLXf3R2m1jt3HDU3ymp5qCZ/dsrKSQyRceM8LsgFpPPGRg45FJZXbmxoa6y7VFb62uhq5qOllnZRw/aKkxtz3UXEGl5/KC4ZPTPNB1UBBse3mtL/AKE1HHe9P1XdTAcM0L+cVRHnmx7eo9fEHmEs67LxdbaHeTSu4VNHTxTttt74f3ttqHgPJ6mN3hI34cx1AUrOKzUqSlxpU7twaSjpLxaNaU0Ya2tBoawgcjIwcUTj6lvE3+kLeKnufrS9q6ap2sq6bcfVL5Le77PK21WdwxVXPjaW8RaecUIyCXuGTgYHn2+/Tk9e0da11Nd9X6lq9QXuo76sqnZOOTI2j3WMHRrRyA+Z5krUnGbet67M+37tdbhwyVkHHZrSW1VaSPZkcD+7i/qcMkfhafNc1eR3M7V8AOWFJZAm9+yV5vWrf9d7f3Ztsvx4XTxGZ0PePaOESRyN91xAAIPI46c87mvysaz+xH1Tsrvfrm5U7Nb32NlNAfZlq64TiMdSyKPkXY6nHxXfKT4542/Vk9sNDWXb/S0NiszHOaHd5UVEmO8qJSOb3Y+AAA5AABYt63JxtK46ICAgICAgICAgICAgICAgINAv2822ljvb7NcdV0kdZG/glbGx8jYneT3taWtI65PLqu+NZ8o3qjqaespYquknjnp5mCSKWNwc17SMggjkQR1XGmJ1zpm2aw0rX6du8XHS1kfASPejd4te09HNIBHwSXjlnXnzuNo68aF1XVafvMWJYjxQzNGGVERPsyM9D5dDkHwVpeo2cYKjqaijqoqukqJaeohcHxSxPLHscPAtcOYPwRxKml+0FuHYu8JktNyklDRLPV0I76ThGG8ckZaXkDq7JXPGNTdfmpe0NufeoHwR3amtMT+R/Z1MI3/3uLnD5EJ4wu6iyrqaisqpKqrqJaioldxSSyvL3vPmXHmfmusuJAPIZJwEEgae0TQ2i2Q6o3Fknt1rkbx0NrZ7NddfIMaecUXnI7HLw8QVzv8AGuftZDfW8y3izaBldQ0lvifY5KiGkpWcMUEclS8MY0ejI2jPiTk9Uhr8Reusrxdj6hpaXZKgqIGtEtZV1M07h4l4kLBn4NY0Kevq2PjaN/aGluGzWq4KtrSxltlmaT918Y42H4hzQuZ+mvjz1VUUj9nS4VVBuLL9i7ozz2a4RxiVnGwuFO6Roc0+8MxjI6rmvjWfpW6XtOu6F9+28gEFyDO9uGmOLMsXLLpKTP8AFi/J7zfDBGAnefTnfiOXtcx7mPaWuaS1zSMEEeII6FdZfiD9Y5zHtexxa5p4muacEHzB6FBJmk999zdOwMpor/8AtKnZybHcohOQPLj5P+riuXMamrGQ1J2iNxL3SsgcLHR8DxIySG3h72PHg5plLw1wycEDITxhd1Fl2uNwu1wluN0rqmurJjmWeokL3vPqSusufTVkumpL7SWSzUj6uvq5BHDG3z6kno0DmT0AT47J16A7PaDoNvNFU1ipC2aoP72tqQMGeYgcTvgMAAdAB6qVvatmcjcSQASTgDquOo8/8bNrv24bP/rChFQJO74y1/c8WcY73HB8849V3xrPlEhMc17Q5pDmkZBB5ELjT9QEBAQEBAQEBAQEBAQEBAQEGlb63evsO0WprrbHujrIaFwikb70ZcQ3iHqA4n5Ls+ua9REHZY0BoPUW09TXXey0N0r6irngqpJ2cckIaRwtYfFnskOyMEl2crWresZksSp2fbBddNbX0FouomY6KeodTxTfxIqd0zjE1w6O4SCR0zjos6va3mciQFx1WvtTa429r71SaJvVDLXSU/E6puVE4Ge1SOA4QwHlIer4yRyx97GN5l+p6s+K96q0JeLLQi80bob5p6Q/ubvbsyQH0ePehf5teBj1W+sWNUHMZByPMI4YQfrQXSNjaC57jhrQMk/AdUElaC2O3D1a6OWOzutNC7mau5Awtx5tZjjd9APVcupGpm13tTy6Y2l1DU2KwW+PUOqKEtbPebmxrqellLckQU/Npc3I9p5OCOQT6eojO9Xa53y6zXS8V9RX1s7syzzvLnu9M9AOgHIdF1nrcd1z32nNuqtg/dv0tHCD04o6iZrh9SFyfrV/GgrrK23Ye1RFU6Yu2kZpAKihqPtkDSeboZcB2Pg8f5hY3FMX8bR2vtTxWPaSptTZAKu9yto425592CHSu+HCMf1BczPbW76UhVEW/wDZ+xHuXDWP/hUdsuFTIfJraSUc/m4LmvjWfrQ7dU1NFNTVdJUS01TBwvilieWPjcPAtcOYPwXWUlWrVFh1/caO0bh28RXOpkZTxalt4bFUNc48LTUx44Jm5Iy7k4Bc5z413v139f8AZ83A0w6Segom6hoG8xNQAmUD80J9rP8ALxJNSlxYiaphmpah1NUxSQTsOHRSsLHtPq08wusvjB8kA8hk8h6oNl0fofUOqI5KuipWU1rh9qpula/uKOnb1LpXcj8G5PolvHZOpr7O+sttdGa4GnKNrqh9dH3D9TVQ7sTTZGImMPOKA9CTlzscXLGM6lsbzZKtmpqNa3St12u+3GobZYn8FzqrdNFS+1w5eWEAZ6Z8M+q7Prl+Ic3J212/sPZwnqnWCnobhSW2OWKqki4Kv7UQ0BryeZLnHhLTy54A5BalvWbJxtfZGu9ddtmKFtdI+Q0NTNRwveckxMcOAZ9A7h+DQua+u4+JdWWhAQEBAQEBAQEBAQEBAQEBB0r/AGujvdkrbPcIu9pK2B8EzPNjgQfnzQUjqpNwuz3ryopaKcmkqHZjdNGXUtxiafZJHR4B54Ic056EZr60j7zUkW3tZgUrRctEPdUAc3U1wAYT8HMyPqVnwa82n7g9pbWWoKWWhsNLBpymkBDpYZDLUkeQkIAZ8WjPquzMcu6jDQejdSa91ALXYaOSqnc7iqJ5Ce7gBPN8r+nn5noCVq3jMlq9W0G3Nn260mLNRYqaic95X1b24dUyYxkjo0DkG9B5kkqVvVpOPm/7Rba32d1RcdG2p0zvekhjMDifMmMtynaeMYiDYHaWJ/GNIxPPlJVzuH0L8LvlXPGNw03ovSWmwP2Fpu1W5w+/BSta/wDuxn9VztdkkZmtnipKOaqmPDHDG6R58g0ZP+y468z77cprze6+71Li6auqZKl5Pm9xd/3VnnrrU8M1TURU9PE6WaV7Y442+L3OOAB8SQEFld/9qnae2E0u+lBnqdNZbXPHPLaggyuH5RLjHkCVjN9qazyKzLabZ9rtYVmhdcW7UlGHSCnfw1EIP8aB3J7PiRzHqAlnY7Lyt07VOoLlqLcSnrJXNdZHW+KWyPjdlk1PIOIyfzF+Q4dOEDos5+O6vaiRaZWL7IG38d/tmqr1dI3toayiks0Lm8ie8AMzmn0HAPmVnVUxOoH1VZK3TepLjYLi3FVb6h9PIccncJ5OHoRgj0K1GLOMZ7X3SQ7oR0PQo49IdtL1/qLb6wXtzuJ9bb4ZZD+csHF/llSv1ee47t/01p6/xd1fLJbrk3GAKqmZJj4FwyFzpZ1pdTsTtPUPL36Mo2E/9KaWMfRrwF3yrnjHesuz22NonbPRaLtXeN8HTxmcj/5C5O13xjM660ZY9Y6QqNMXWlb9ilaO77oBroHt9x7OgLT4fTwKS8LOqJ7s7aaj26vLqS7wGaglcRSXCNh7moHl+V/mw8/LI5qkvUrmxtW2faC1ro6kitlX3N/tsQDY4qx7hNE0fdbKMnHo4Ox6LlzKTdiSJ+1pS/Zj3Ghqnv8AHISXFvAD8QzP6Lng15ov1Jq/cXffVFHYIIGd13nHDQUoIp4OhmlceZwD7x+DRk89cmWbbpcrbbSlHonRNs01QuMjKOLD5SMGWQnie8/FxJ9OQU7eqycjYlx0QEBAQEBAQEBAQEBAQEBAQEGM1Lp+y6ltUlqv1spbjRSc3RTsDhnzHUH1GChZ1C9/7LWh6yodLarperUHHPdNkZMxvoOMcX1JWvOseEfWn+y5oShnbNdbjebtwnPdPlbDG70PAA7/ACTzp4RM2mrBZdN2tlssNspbdRs8IqeMNGfM+Z9TkrLcnHFqTVGm9Nxsff77bbWH82faqlsZd8ATk/JOOd45NPajsGoqd1RYrzb7nE33nUtQ2Th+ODy+acO9ZRHRBqW8tf8AszajVVaDh0dpqA0+pjLR+pXZ9cvx50gcIDfIYVUEtdk7TLdRbw0NRPHx01nidXyZ8ONuGxD+9wd/SuavprE7V84vb6O62qqtlwgbUUlVC6GaJ3g9jhgj6FSWeeu7uha/b3WtVYasPkps97Q1DhyngJ9l38w91w8x6hWl6hZytQRxIuiXjWujpdvqgh13oTJXaakcebn44p6PPlIBxtH42+q5fXtqe5xqei9N3TVuqKHTtohL6yrk4BxA4iaPee/ya0ZJ+GPFdt45J16H6E01btH6St2nLW0imooQwOI9qR3i57vVziSfipW9Wk4qz23NMtt+t7ZqeCPhju1MYZyOs0OME/Fjm/2LeKnue+q+rTC9vZNrvtmxdjYTl1K6enP9Mz8foQp6+rZ+JWWWhB0b3eLTZKI1t4uVHb6YcjLUzNjZnyy4jmh1jtNa10lqWZ0Fg1JarlM0ZdFT1TXvA8+EHOPVd5Y5LKyt1t1BdrfLQXOip62kmbwyQzxh7Hj1B5FcdQ1qfsybe3Sd89skulje457ummD4h8GyA4+AK1N1i4jGWjsq6Op6gSXK/wB8rowc920xwg/EtaT9CE86eETJovR+mtG239n6atFNb4XYLzGMvkI6vecucfiVy3rUnGeXHRAQEBAQEBAQEBAQEBAQEBAQEBAQEHUvFWaC01lc2MymngfKGDxdwtJx88IKj7U7T1u9dLcNwNXamq4ZKyqfHEIGNe8luM83cmsbkNa0DwHRUuuekpny91o2srPqLY7dZsdrupfU07GVNLUsbwCphcT7EjM8wS1zXN5jqOi7P9Ry/wCavTpS8Q6g0zbL5Tt4YrhSRVLG5zwh7Q7HyzhSWntk0EXdqquFFsXqAZw6pbDTt/rmYD+mVrP1nXxQ0+Koitn2F7IIdM6g1C9g4qusZSRuPjwxM4j/AJSfosbUxFkFhRG3aI0hpjVOgJzqO4UtofROD6O5zcm08riGgOPVjiQ0j4HxAXc3lZ1JYoxqiw3XTV9qbLeaV1NWU7sPbnLXA82va7wc1w5hw8Qqz2lZx0qGqqaGtgraOd9PU08jZYZWHDo3tOWuHqCAUcXa7M9NpG9Wu4bg2iiZBfLvLwXaMEFtPM0AyMjH3WPd+9x14x5ACeu/Fs8+pjWWkMdseyC57OT17WAyWqshqgeoaT3bv0fn5LWfrO56UjVEVyuxFXNn2tuFDn26S7S8vIPjjcP1yp7+q4+J5WW3zK9scbpHkNa0EknoAgoPfbnqDe7eKCj+1lorqt0NvjkJMVHTjJyG+fA0uJHNx+WK/Ij/AOqkPczs+v0DpCXWem9WV0lfZw2ok442xOwCMviczm1wznBzkZGVya76auOe1itnNQ1uq9sbBqC4ta2srKQOnwMBzwS0uA6AlufmsWcrcvY21cdEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQCAQQRkFBp2hNBUeiblcjYK6eGzV8rqh1rkaHRwTnGXRO8WtIHNhyPDGF23rknFO+1DqeLUu8N1lpXd5TW1rbfE4c+IxZ4yP63OHyVMz0lq9q6G1drlsu22m7VUAtmpbZTxyg+IeIxxD5HKnfqs+NlXHVfu3Ddm023lptAOJK+5iQjzZExxP8Ak5i3j6xv4p6FtJfXsuWn9k7Iafa5hZLVxvrH5Hj3r3OH+PCp6+rZ+JOWWlU+3Bq6SW5WjRNNLiGKP7fWNB957iWxNPwAe75hbxP1Pd/EY6TqWbhadg0JdJGC/wBDG7/TVdI7BkAHEaCRx8WuwTGT7ruXgcLV9e2Z79I4ljkilfFLG+ORji17HjDmuBwQR0IPJdZTV2PdYSWDcwWCeXFBfmdyWk8m1DAXRu+JHE35jyWdT03i+111NVre6VoF+241FZ+DjdVW2eNg/PwEt/yAXZ9cvx5vtJLQSMEjJVUFm+wldmsuGqLG4+1JHBWRj+UuY7/dixtT/mtSsKOKthFRSTU7jgSscwnyyMf90HnjtzdpNv8Adq119ex0f7JuRgrGkc2sBdFJ9ASfkq33EJ6q824ekIteWeC0Vl4qaeySuElZBSYa6saCHNYZOZazIBPCMnlzHWcvFrOtktdBR2u201ut9PHTUlNE2KGKMYaxjRgAfALjrsoCAgICAgICAgICAgICAgICAgICAgICAgICDXNzr67TG3t+v7DiWhoJZYv/AHA0hn+RC7Prl9RRHZWys1Lu3py1Vv84KavbLUcX/MbGDK4H48H6qlvpGe69ER4KS4gpL2wtVsv+6X7IppQ+lsUH2Y4OQZ3Hil+nsN+LSqZnpLd9ojsNrqr5fKGy0TS6pr6hlNEB+J7g3Pyzn5LTE9vSuy0EFqs9Ha6UYgo4GQRDyaxoaP0Ci9DtnwQUE7TVbJXb5ame857maOBvo1kLB/vn6qufiOvrq9nzTQ1Vu7YrdI97IIZvtszmOLXcMPt4BHMZcGjPqlvIZna2Ptd6ag0/u7NV0rGsgvNM2uLW+AlyWSfUtDvi4rmb6NzlRno2tltur7LcYXFslNcaeVpHmJWlark+vS4KK4fBB5z7vacfpPcu/WIsLIoKx76fPWF/txn+1wHyVp8Qs5WW7PGq2aP3as9xqZRHRVLzRVbicARy4AcfQPDD8iuanY7m8r0CHgpLCCiva0scNm3puMkDA2K5wRVxaPxuBa/6uYT81XPxHf1aDsy3+XUOzFiqKiQyVFJG6hlcfEmFxY0/2hqnqcqmb2JKXGhAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQajvNZKjUW1mpLNSNLqmpt8ghaPFzwOJrfmWgfNdn1zU7FAtFahrNK6ttmpKBodUUFQ2Zsb+QePBzD5AtJHzVbOoy8q8Gkd8ttr/AGuOqfqSjtU5YDLS3CQQyRnqOfJ3xaSFPxqs1Gmbvdo7TlptM9BoeqZeLvK0sZVMafs1MT9/J/iOHQDlnxPQ9mf65dz8U9qJpaiokqKiV8s0ry+SR5y57ickk9SSSVtJYnsZbezV19k19coCKKh4oLdxD+LMRh8g9GAlufxOP4VnV/FMT9W3U1AoKG9qm2Ptu+N9c5pDKwQ1cZx4h0bWn/JjlXPxHf13eyFXRUW91BFK4N+2UdRTsJ/Fwh4H+BTXwx9Znts3WCt3SoLdC4OdbrY1s3o+R7n4/t4T81zHx3f1FG21qkvm4WnrTE0l1TcoGnHRoeHOPyaCVq/GZ9ekY8FFcQVx7Z23stztVPry1wF89uj7i4tYObqfOWyf0EnP5XZ6Leb+Mbn6qURyIK2ktRsR2ibXBZaXTuv6iSmnpWCKC6FpeyVgGGiXGS1wHLiwQfE4Pji5/imd/wBS1ed6NsbXbnVsmsLZUgNy2Kkl7+V84gxuTn44WfGteUUs3g1tPuBr2t1HJAaaB4bDSwOOTFCzPCCfM5Lj6lVk4lb2rfdlCy1Fl2UtP2pjmSV84a4McMEMkd7H1aGn5qevquJyJWWWhAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEFV+0F2fblLd6vVOg6ZtTHUvM1Xa2ENex55ufDnkQTklnIgnlnOBua/qesfxW26W+vtVU6lulDVUE7Dh0VTC6JwPwcAtpvy3UVbcqltPbqOprZ3nDY6eJ0rifg0EoJ02i7N+ob5Vw3HW0clktQIcaTiH2qcfhwP4Q8yfa8gPFZuv84Mf1YfVNVq7T1BT2DbPQ9DUw0cDWtkrKptNSxNA5Rsb7z3Y8TyA8yc4x/wDW72fGlbc7619Rrh2h9x7BHpy8ulEUUkbj3TpD7rHBxPDxfdcCWuyPDIXbn9jk175U6rLat/bb0ZJW2W263o4i59u/4WuwOYhe7LHn0a8kf1reL+J7n6q5pu71mn9QW++W84q6CpZURZ8C5pzg+h5g+hW056bZvpE6q11LqqCeSqtmpY23OgnfzPA4Broj5Oic0sI6AN81yfGtfUo9irQ0lbf6vXdbCRS0LXUtASPfmcMSOHo1p4fi8+S5u/jWJ+rbKaiG95t7W6S1BBpDSto/1BqaZzWmAE8ELne6whvNzz48IxgcyQtTPWbrnpnNC37cysljpNwNCUFLS1Y4PtFvrGzCLI92aIkkNPhlpcB1GOY5ZPwlv6hrejs2V0NZPetvI2T00hL32lzw18R8T3LjyLfykgjwBPgNTX9Z1j+K73qz3ayVbqW82utts7Tgx1UDoj/kOfyW0+OrSQT1k7YKOGWplecNjhYZHE/BuSUE7bJ9nm+325U921tRS2myxuDzRzezUVf5S3xjYepOHEcgBnKzdfxvOP6uNBFHBCyGFjY42NDWMaMBoHIADoFNV9oCAgICAgICAgICAgICAgICAgICAgICAgICAgICDhqqWmqmcFTTxTN8pGBw/VApaSlpWcFNTxQN8o2Bo/RBzICCv3bL0I27aTh1rb4P+Ps/s1TmD2n0pPjy/A4hw8gXLeb+MbnrrN9mjdul1rp+Gw3qsYzU1DHwPEjsGsjb4St83Y94efPwK5qcM66ly70NFc7XVW64wR1FHUxOinikHsvY4YIPyWW3n1utolmkr3JJaa+G76dqKiSOguMEgkYSwkOhe4chIzwI6jDhyPKsvULOPrQt6sldajonWdTNS2SapFRR3GKPjktc5wHPDfvRPHJ7fMBw5gpf7HZfyr56Gt1itOkrbbtMmB1ogga2lfC8Pa9v4uIcnEnJJ6klSqsaJ2gN3bdt5Y5KOhmhqdS1LMUtNni7kH/myDo0dAfePLwyRrOeua1xGvY50VV3C43Dc6/95UTzvkioJZubpHuP76fPmT7AP867q/jOJ+rPrCgg46iCCoj7ueKOVh+69ocPoUHHSUNHSZ+y0kEGfHu4w3/YIOwgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgIOKspoKykmpKqJk0EzHRyRvGWvaRggjqCCgo1vltFfdt7/JdbPFVz6edL3lHWwlxfSHPJkhHNpHgH+BHXOQqy9R1njS7ruHre7Ws225ayvNXREcLoZK1xa4eTuftD45XeRztbn2fdPa0vtwltlvsDLnpSvc1l2jrw6Ojc0eD2vHMTN+66PLh4HkuasdzK2PdLs16mslRLXaNc6/W3Jc2nc5rauIeWDhsnxGD6Lk07cX8RnbRubpeSS222PV9nc8kPp6eOpiDj/K0Yz6hd9Vn3G/7U7B6v1jeWXTWEFbZ7S5/eVElWSKuq9Gtd7Qz+N3h0BXLqRqZt+rl2i3UVptlNbLbTR0tHSxNighjGGsY0YACmq7SAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICD8e1r2lr2hzXDBBGQQgwJ0To01X2o6TsPf5z3n7Oi4s+eeFd7XORnYo44o2xxsaxjRhrWjAA9AuOvpAx8fqgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgICD/2Q=='''


def get_embedded_default_logo() -> Optional[bytes]:
    try:
        return base64.b64decode(DEFAULT_LOGO_B64)
    except Exception:
        return None


# =============================================================================
# Datenmodelle
# =============================================================================

@dataclass
class Operation:
    op_type: str
    diameter: Optional[float] = None
    length: Optional[float] = None
    depth: Optional[float] = None
    volume: float = 0.0
    count: int = 1
    x: Optional[float] = None
    y: Optional[float] = None
    z: Optional[float] = None
    production_state: Optional[str] = None
    plunge_type: Optional[str] = None


@dataclass
class Part:
    name: str
    length: float = 0.0
    width: float = 0.0
    height: float = 0.0
    part_no: str = ""
    part_id: str = ""
    unit: str = ""
    profile: str = ""
    surface: str = ""
    grade: str = ""
    user_attribute_2: str = ""
    volume_m3: float = 0.0
    attributes: Dict[str, str] = field(default_factory=dict)


@dataclass
class AnalysisResult:
    file_name: str
    part_count: int
    operation_count: int
    total_operation_count: int
    total_volume: float
    machined_volume: float
    operations: List[Operation]
    parts: List[Part]
    part_dimensions: Optional[Dict[str, float]] = None


# =============================================================================
# BVX Parser
# =============================================================================

class BVXParser:
    """Parser für BVX-Dateien (XML und Text-Format)."""

    OPERATION_TYPES = [
        'Drilling', 'SawCut', 'Slot', 'Step', 'Pocket', 'BlindSlot', 'BlindStep',
        'Mill', 'Countersink', 'Thread', 'FrameBox', 'BirdsMouth', 'Mortise',
        'Tenon', 'Notch', 'Rabbet', 'Chamfer', 'Groove', 'Dado', 'LapJoint',
        'DovetailJoint', 'FingerJoint', 'ScarfJoint', 'HalfLap', 'CrossLap',
        'LowerBoomSingleStepJoint', 'CADPosition', 'CADPositionList', 'Kappen'
    ]

    def parse(self, file_content: str, file_name: str = "uploaded.bvx") -> AnalysisResult:
        """Analysiert BVX-Dateiinhalt und gibt Analyseergebnis zurück."""
        if file_content.strip().startswith('<?xml') or '<RectangularPart' in file_content:
            return self._parse_xml_format(file_content, file_name)
        return self._parse_text_format(file_content, file_name)

    def _extract_xml_attribute(self, tag: str, attr_name: str) -> Optional[str]:
        """Extrahiert XML-Attributwert aus einem Tag."""
        pattern = rf'{re.escape(attr_name)}="([^"]*)"'
        match = re.search(pattern, tag, re.IGNORECASE)
        return match.group(1) if match else None

    def _extract_all_xml_attributes(self, tag: str) -> Dict[str, str]:
        """Extrahiert alle XML-Attribute aus einem Tag."""
        return {key: value for key, value in re.findall(r'([\w:.-]+)="([^"]*)"', tag)}

    def _get_attr_first(self, attrs: Dict[str, str], keys: List[str], default: str = "") -> str:
        """Sucht ein Attribut case-insensitive über mehrere mögliche Namen."""
        lower_map = {k.lower(): v for k, v in attrs.items()}
        for key in keys:
            value = lower_map.get(key.lower())
            if value is not None:
                return value
        return default

    def _safe_float(self, value: Optional[str], default: float = 0.0) -> float:
        """Sicher einen String zu Float konvertieren."""
        if value is None or value == "":
            return default
        try:
            return float(str(value).replace(',', '.'))
        except (ValueError, TypeError):
            return default

    def _make_part_from_tag(self, tag: str, fallback_name: str) -> Part:
        attrs = self._extract_all_xml_attributes(tag)

        name = self._get_attr_first(attrs, ['Name', 'PartName'], fallback_name)
        dim_x = self._safe_float(self._get_attr_first(attrs, ['DimensionX', 'Length', 'Laenge']))
        dim_y = self._safe_float(self._get_attr_first(attrs, ['DimensionY', 'Width', 'Breite']))
        dim_z = self._safe_float(self._get_attr_first(attrs, ['DimensionZ', 'Height', 'Hoehe', 'Höhe']))

        # BVX-Grundannahme für Verladung:
        # X = Länge, Y = Breite, Z = Höhe
        volume_m3 = (dim_x * dim_y * dim_z) / 1_000_000_000 if dim_x and dim_y and dim_z else 0.0

        part_no = self._get_attr_first(attrs, ['PartNo', 'PartNumber', 'Number', 'Bauteilnummer', 'PieceNo'])
        part_id = self._get_attr_first(attrs, ['PartId', 'PartID', 'Id', 'ID', 'Guid'])
        unit = self._get_attr_first(attrs, ['Unit', 'Pak', 'Package', 'Paket'])
        profile = self._get_attr_first(attrs, ['Profile', 'Profil'])
        surface = self._get_attr_first(attrs, ['Surface', 'Oberflaeche', 'Oberfläche'])
        grade = self._get_attr_first(attrs, ['Grade', 'Quality', 'Qualitaet', 'Qualität'])
        user_attribute_2 = self._get_attr_first(attrs, ['User_Attribut_2', 'User_Attribute_2', 'UserAttribut2'])

        return Part(
            name=name,
            length=dim_x,
            width=dim_y,
            height=dim_z,
            part_no=part_no,
            part_id=part_id,
            unit=unit,
            profile=profile,
            surface=surface,
            grade=grade,
            user_attribute_2=user_attribute_2,
            volume_m3=volume_m3,
            attributes=attrs,
        )

    def _parse_xml_format(self, file_content: str, file_name: str) -> AnalysisResult:
        """Parst XML-Format BVX-Dateien."""
        parts: List[Part] = []
        operations: List[Dict[str, Any]] = []

        # RectangularPart mit Inhalt
        part_matches = re.finditer(r'<RectangularPart\b([^>]*)>([\s\S]*?)</RectangularPart>', file_content, re.IGNORECASE)
        for i, match in enumerate(part_matches):
            attrs_text = match.group(1)
            content = match.group(2)
            full_tag = f'<RectangularPart{attrs_text}>'
            part = self._make_part_from_tag(full_tag, f'Bauteil_{len(parts) + 1}')
            parts.append(part)

            op_pattern = '|'.join(self.OPERATION_TYPES)
            self_closing = re.findall(rf'<({op_pattern})\s+([^>]*)/>', content, re.IGNORECASE)
            content_tags = re.findall(rf'<({op_pattern})\s+([^>]*)>[\s\S]*?</\1>', content, re.IGNORECASE)

            for op_type, attrs in self_closing + content_tags:
                op = self._parse_operation(op_type, f'<{op_type} {attrs}>')
                operations.append(op)

            # Kappen grob als zwei Sägeschnitte je Bauteil erfassen
            blade_thickness = 6
            if part.width and part.height:
                operations.append({
                    'type': 'Kappen',
                    'diameter': blade_thickness,
                    'length': part.width,
                    'depth': part.height,
                })
                operations.append({
                    'type': 'Kappen',
                    'diameter': blade_thickness,
                    'length': part.width,
                    'depth': part.height,
                })

        # Self-closing RectangularPart tags
        self_closing_parts = re.finditer(r'<RectangularPart\b([^>]*)/>', file_content, re.IGNORECASE)
        for match in self_closing_parts:
            full_tag = f'<RectangularPart{match.group(1)}/>'
            parts.append(self._make_part_from_tag(full_tag, f'Bauteil_{len(parts) + 1}'))

        # Globale Operations-Sektion
        global_ops_match = re.search(r'<Operations>([\s\S]*?)</Operations>', file_content, re.IGNORECASE)
        if global_ops_match:
            ops_content = global_ops_match.group(1)
            global_ops = re.findall(r'<([A-Z][a-zA-Z]+)\s+([^>]*)/>', ops_content)
            for op_type, attrs in global_ops:
                op = self._parse_operation(op_type, f'<{op_type} {attrs}/>')
                operations.append(op)

        return self._build_result(file_name, parts, operations)

    def _parse_operation(self, op_type: str, tag: str) -> Dict[str, Any]:
        """Parst einzelne Operation aus XML-Tag."""
        x = self._safe_float(self._extract_xml_attribute(tag, 'X'))
        y = self._safe_float(self._extract_xml_attribute(tag, 'Y'))
        z = self._safe_float(self._extract_xml_attribute(tag, 'Z'))

        drill_diam = self._safe_float(self._extract_xml_attribute(tag, 'DrillDiam'))
        hole_depth = self._safe_float(self._extract_xml_attribute(tag, 'HoleDepth'))
        dim_x = self._safe_float(self._extract_xml_attribute(tag, 'DimensionX'))
        dim_y = self._safe_float(self._extract_xml_attribute(tag, 'DimensionY'))
        dim_z = self._safe_float(self._extract_xml_attribute(tag, 'DimensionZ'))
        depth_attr = self._safe_float(self._extract_xml_attribute(tag, 'Depth'))
        prod_state = self._extract_xml_attribute(tag, 'ProductionState')
        plunge = self._extract_xml_attribute(tag, 'PlungeType') or self._extract_xml_attribute(tag, 'PocketPlungeType')

        diameter = None
        depth = None
        length = None

        if op_type == 'Drilling':
            diameter = drill_diam if drill_diam > 0 else None
            depth = hole_depth if hole_depth > 0 else None
        elif op_type == 'Slot':
            diameter = dim_x if dim_x > 0 else None
            length = dim_y if dim_y > 0 else None
            depth = z if z > 0 else (depth_attr if depth_attr > 0 else None)
        elif op_type == 'Step':
            diameter = y if y > 0 else None
            length = z if z > 0 else None
            depth = 20
        elif op_type == 'Pocket':
            diameter = dim_x if dim_x > 0 else None
            length = dim_y if dim_y > 0 else None
            depth = dim_z if dim_z > 0 else (depth_attr if depth_attr > 0 else None)
        elif op_type == 'SawCut':
            diameter = dim_x if dim_x > 0 else None
            length = dim_y if dim_y > 0 else None
            depth = dim_z if dim_z > 0 else (depth_attr if depth_attr > 0 else None)
        else:
            diameter = dim_x if dim_x > 0 else (drill_diam if drill_diam > 0 else None)
            depth = hole_depth if hole_depth > 0 else (depth_attr if depth_attr > 0 else (z if z > 0 else None))
            length = dim_x if dim_x > 0 else None

        return {
            'type': op_type,
            'diameter': diameter,
            'depth': depth,
            'length': length,
            'x': x,
            'y': y,
            'z': z,
            'production_state': prod_state,
            'plunge_type': plunge,
        }

    def _parse_text_format(self, file_content: str, file_name: str) -> AnalysisResult:
        """Parst Text-Format BVX-Dateien."""
        lines = [line.strip() for line in file_content.split('\n')]
        parts: List[Part] = []
        operations: List[Dict[str, Any]] = []

        for i, line in enumerate(lines):
            if 'BEGIN PART' in line or 'PART_DEF' in line:
                name = self._extract_text_value(line, 'NAME') or f'Part_{len(parts) + 1}'
                dims = self._extract_dimensions(lines, i)
                volume_m3 = dims['length'] * dims['width'] * dims['height'] / 1_000_000_000
                parts.append(Part(name=name, volume_m3=volume_m3, **dims))

            if 'OPERATION' in line:
                if 'DRILL' in line or 'BOHR' in line:
                    diameter = self._extract_number(line, ['DIA', 'DIAMETER', 'D'])
                    depth = self._extract_number(line, ['DEPTH', 'TIEFE'])
                    if diameter and depth:
                        operations.append({
                            'type': 'Bohrung',
                            'diameter': diameter,
                            'depth': depth,
                            'x': self._extract_number(line, ['X']),
                            'y': self._extract_number(line, ['Y']),
                            'z': self._extract_number(line, ['Z']),
                        })

                if 'MILL' in line or 'FRÄS' in line or 'FRAS' in line:
                    diameter = self._extract_number(line, ['DIA', 'DIAMETER', 'D', 'WIDTH'])
                    depth = self._extract_number(line, ['DEPTH', 'TIEFE', 'Z'])
                    length = self._extract_number(line, ['LENGTH', 'LÄNGE', 'L'])
                    if diameter and depth:
                        operations.append({
                            'type': 'Fräsung',
                            'diameter': diameter,
                            'depth': depth,
                            'length': length or diameter,
                            'x': self._extract_number(line, ['X']),
                            'y': self._extract_number(line, ['Y']),
                        })

                if 'COUNTERSINK' in line or 'SENK' in line:
                    diameter = self._extract_number(line, ['DIA', 'DIAMETER', 'D'])
                    depth = self._extract_number(line, ['DEPTH', 'TIEFE'])
                    if diameter and depth:
                        operations.append({
                            'type': 'Senkung',
                            'diameter': diameter,
                            'depth': depth,
                            'x': self._extract_number(line, ['X']),
                            'y': self._extract_number(line, ['Y']),
                        })

                if 'THREAD' in line or 'GEWINDE' in line:
                    diameter = self._extract_number(line, ['DIA', 'DIAMETER', 'D', 'M'])
                    length = self._extract_number(line, ['LENGTH', 'LÄNGE', 'L'])
                    if diameter and length:
                        operations.append({
                            'type': 'Gewinde',
                            'diameter': diameter,
                            'length': length,
                            'x': self._extract_number(line, ['X']),
                            'y': self._extract_number(line, ['Y']),
                        })

        if not parts:
            parts.append(Part(name='Bauteil', length=1000, width=500, height=200, volume_m3=0.1))

        return self._build_result(file_name, parts, operations)

    def _extract_text_value(self, line: str, key: str) -> Optional[str]:
        """Extrahiert Wert aus Text-Zeile."""
        pattern = rf'{key}[=:\s]+([^\s,;]+)'
        match = re.search(pattern, line, re.IGNORECASE)
        return match.group(1) if match else None

    def _extract_number(self, line: str, keys: List[str]) -> Optional[float]:
        """Extrahiert Zahlenwert aus Text-Zeile."""
        for key in keys:
            pattern = rf'{key}[=:\s]+([\d.]+)'
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                return float(match.group(1))
        return None

    def _extract_dimensions(self, lines: List[str], start_idx: int) -> Dict[str, float]:
        """Extrahiert Dimensionen aus Textzeilen."""
        dims = {'length': 1000, 'width': 500, 'height': 200}
        for i in range(start_idx, min(start_idx + 20, len(lines))):
            line = lines[i]
            length = self._extract_number(line, ['LENGTH', 'LÄNGE', 'LAENGE', 'L'])
            width = self._extract_number(line, ['WIDTH', 'BREITE', 'W'])
            height = self._extract_number(line, ['HEIGHT', 'HÖHE', 'HOEHE', 'H'])
            if length:
                dims['length'] = length
            if width:
                dims['width'] = width
            if height:
                dims['height'] = height
            if 'END PART' in line or line == '':
                break
        return dims

    def _calculate_volume(self, op: Dict[str, Any]) -> float:
        """Berechnet Volumen einer Operation in m³."""
        op_type = op.get('type', '')
        diameter = op.get('diameter') or 0
        depth = op.get('depth') or 0
        length = op.get('length') or 0

        volume_mm3 = 0

        if op_type == 'Drilling':
            radius = diameter / 2
            volume_mm3 = math.pi * radius ** 2 * depth
        elif op_type in ['Slot', 'Step', 'Pocket']:
            width = diameter or length
            vol_length = length or width
            vol_depth = depth or 10
            volume_mm3 = width * vol_length * vol_depth
        elif op_type in ['Kappen', 'SawCut']:
            blade_thickness = diameter or 6
            width = length or 100
            height = depth or 100
            volume_mm3 = width * height * blade_thickness
        else:
            if diameter and depth:
                radius = diameter / 2
                volume_mm3 = math.pi * radius ** 2 * depth
            elif diameter and length and depth:
                volume_mm3 = diameter * length * depth

        return volume_mm3 / 1_000_000_000

    def _group_operations(self, operations: List[Dict[str, Any]]) -> List[Operation]:
        """Gruppiert identische Operationen."""
        groups: Dict[str, List[Dict[str, Any]]] = {}

        for op in operations:
            diameter = f"{op.get('diameter', 0):.2f}" if op.get('diameter') else 'none'
            length = f"{op.get('length', 0):.2f}" if op.get('length') else 'none'
            depth = f"{op.get('depth', 0):.2f}" if op.get('depth') else 'none'
            prod_state = op.get('production_state') or 'active'
            plunge = op.get('plunge_type') or 'none'
            key = f"{op['type']}_{diameter}_{length}_{depth}_{prod_state}_{plunge}"

            if key not in groups:
                groups[key] = []
            groups[key].append(op)

        result: List[Operation] = []
        for ops in groups.values():
            first = ops[0]
            total_volume = sum(self._calculate_volume(op) for op in ops)
            result.append(Operation(
                op_type=first['type'],
                diameter=first.get('diameter'),
                length=first.get('length'),
                depth=first.get('depth'),
                volume=total_volume,
                count=len(ops),
                x=first.get('x'),
                y=first.get('y'),
                z=first.get('z'),
                production_state=first.get('production_state'),
                plunge_type=first.get('plunge_type'),
            ))

        return result

    def _build_result(self, file_name: str, parts: List[Part], operations: List[Dict[str, Any]]) -> AnalysisResult:
        """Erstellt Analyseergebnis."""
        total_operation_count = len(operations)
        grouped_ops = self._group_operations(operations)

        total_volume = sum((p.volume_m3 or (p.length * p.width * p.height / 1_000_000_000)) for p in parts)
        machined_volume = sum(op.volume for op in grouped_ops)

        part_dims = None
        if parts:
            part_dims = {
                'length': parts[0].length,
                'width': parts[0].width,
                'height': parts[0].height,
            }

        return AnalysisResult(
            file_name=file_name,
            part_count=len(parts),
            operation_count=len(grouped_ops),
            total_operation_count=total_operation_count,
            total_volume=total_volume,
            machined_volume=machined_volume,
            operations=grouped_ops,
            parts=parts,
            part_dimensions=part_dims,
        )


# =============================================================================
# Allgemeine Hilfsfunktionen
# =============================================================================

def read_uploaded_text(uploaded_file) -> str:
    raw = uploaded_file.read()
    for encoding in ('utf-8', 'latin-1', 'cp1252'):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode('utf-8', errors='ignore')


def format_volume(volume: float) -> str:
    """Formatiert Volumen für Anzeige."""
    if volume < 0.001:
        return f"{volume * 1_000_000:.2f} mm³"
    if volume < 1:
        return f"{volume * 1000:.4f} dm³"
    return f"{volume:.6f} m³"


def parts_to_dataframe(parts: List[Part], density_kg_m3: float = 500.0) -> pd.DataFrame:
    rows = []
    for idx, part in enumerate(parts, start=1):
        volume_m3 = part.volume_m3 or (part.length * part.width * part.height / 1_000_000_000)
        row = {
            'Index': idx,
            'Name': part.name,
            'Bauteilnummer': part.part_no or part.name,
            'PartId': part.part_id,
            'Pak/Unit': part.unit,
            'Profil': part.profile,
            'Oberfläche': part.surface,
            'Qualität': part.grade,
            'User_Attribut_2': part.user_attribute_2,
            'Länge_mm': float(part.length or 0),
            'Breite_mm': float(part.width or 0),
            'Höhe_mm': float(part.height or 0),
            'Volumen_m3': float(volume_m3 or 0),
            'Gewicht_kg': float((volume_m3 or 0) * density_kg_m3),
        }
        # Alle BVX-Attribute zusätzlich verfügbar machen, damit sie z. B.
        # für Decke/Bauabschnitt oder spätere Kopf-/Sortierfelder ausgewählt werden können.
        for attr_key, attr_value in (part.attributes or {}).items():
            col = f'BVX_{attr_key}'
            if col not in row:
                row[col] = attr_value
        rows.append(row)
    return pd.DataFrame(rows)


def read_parts_excel_to_dataframe(uploaded_excel, density_kg_m3: float = 500.0) -> Tuple[pd.DataFrame, List[str]]:
    """Liest eine Bauteile-Excel als Ersatz für BVX ein.

    Erwartet bevorzugt ein Blatt "Bauteile". Falls es nicht existiert, wird das
    erste Blatt gelesen. Mindestfelder sind Länge_mm, Breite_mm und Höhe_mm.
    Weitere Attribute werden unverändert für Sortierung/Kopfbereiche übernommen.
    """
    messages: List[str] = []
    if uploaded_excel is None:
        return pd.DataFrame(), ['Keine Bauteile-Excel geladen.']

    try:
        xls = pd.ExcelFile(uploaded_excel)
        sheet_name = 'Bauteile' if 'Bauteile' in xls.sheet_names else xls.sheet_names[0]
        df = normalize_columns(pd.read_excel(xls, sheet_name=sheet_name))
    except Exception as exc:
        return pd.DataFrame(), [f'Bauteile-Excel konnte nicht gelesen werden: {exc}']

    if df.empty:
        return pd.DataFrame(), ['Bauteile-Excel enthält keine Zeilen.']

    # Häufige alternative Spaltennamen normalisieren.
    # V92: zusätzlich Produktionslisten-Format lesen, z. B.:
    # GES, STK, Bezeichnung, Pak, Nr.PL, PB, Höhe, Breite, Länge, Fläche, m3, Gewicht.
    alias_map = {
        'Länge': 'Länge_mm', 'Laenge': 'Länge_mm', 'Laenge_mm': 'Länge_mm', 'Length': 'Länge_mm', 'X': 'Länge_mm', 'DimensionX': 'Länge_mm',
        'Breite': 'Breite_mm', 'Width': 'Breite_mm', 'Y': 'Breite_mm', 'DimensionY': 'Breite_mm',
        'Höhe': 'Höhe_mm', 'Hoehe': 'Höhe_mm', 'Hoehe_mm': 'Höhe_mm', 'Height': 'Höhe_mm', 'Z': 'Höhe_mm', 'DimensionZ': 'Höhe_mm',
        'Bauteilnr': 'Bauteilnummer', 'Bauteil_Nr': 'Bauteilnummer', 'Bauteil-Nr': 'Bauteilnummer', 'PartNo': 'Bauteilnummer', 'Part_No': 'Bauteilnummer',
        'Bezeichnung': 'Name', 'Beschreibung': 'Name',
        'Paket': 'Pak/Unit', 'Pak': 'Pak/Unit', 'Unit': 'Pak/Unit',
        'STK': 'Stück', 'Stk': 'Stück', 'Stueck': 'Stück', 'Stückzahl': 'Stück', 'Anzahl': 'Stück', 'GES': 'GES',
        'Profile': 'Profil', 'Surface': 'Oberfläche', 'Oberflaeche': 'Oberfläche', 'Grade': 'Qualität', 'Qualitaet': 'Qualität',
        'Volumen': 'Volumen_m3', 'Volume_m3': 'Volumen_m3', 'm3': 'Volumen_m3', 'M3': 'Volumen_m3',
        'Gewicht': 'Gewicht_kg', 'Weight_kg': 'Gewicht_kg',
        'Fläche': 'Fläche_m2', 'Flaeche': 'Fläche_m2', 'm2': 'Fläche_m2', 'M2': 'Fläche_m2',
    }
    source_by_target: Dict[str, str] = {}
    rename_map: Dict[str, str] = {}
    for c in df.columns:
        source_name = str(c).strip()
        target_name = alias_map.get(source_name, source_name)
        rename_map[c] = target_name
        source_by_target.setdefault(target_name, source_name)
    df = df.rename(columns=rename_map)

    required_order = [
        'Index', 'Stück', 'Name', 'Bauteilnummer', 'PartId', 'Pak/Unit', 'Profil', 'Oberfläche', 'Qualität',
        'User_Attribut_2', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Volumen_m3', 'Gewicht_kg'
    ]
    for col in required_order:
        if col not in df.columns:
            df[col] = 1 if col == 'Stück' else ('' if col not in {'Index', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Volumen_m3', 'Gewicht_kg'} else 0)

    df = df.dropna(how='all').copy().reset_index(drop=True)
    if df.empty:
        return pd.DataFrame(), ['Bauteile-Excel enthält keine verwertbaren Zeilen.']

    if (pd.to_numeric(df['Index'], errors='coerce').fillna(0) == 0).all():
        df['Index'] = range(1, len(df) + 1)

    for col in ['Länge_mm', 'Breite_mm', 'Höhe_mm', 'Volumen_m3', 'Gewicht_kg']:
        # Pandas 3 / Python 3.14 rejects writing calculated fractional
        # volumes into an int64 column (even if its values are currently 0).
        # Import all measured quantities as real float columns *before*
        # filling missing volume and weight, preserving Excel decimals.
        df[col] = (
            pd.to_numeric(
                df[col].astype(str).str.replace(',', '.', regex=False),
                errors='coerce',
            ).fillna(0.0).astype('float64')
        )
    df['Stück'] = pd.to_numeric(df['Stück'].astype(str).str.replace(',', '.', regex=False), errors='coerce').fillna(1).round().astype(int).clip(lower=1)

    # V92: Produktionslisten haben Länge/Breite oft in Meter, Höhe aber in mm.
    # Wenn eine Dimensionsspalte kleine Werte enthält und die Quelle nicht eindeutig _mm ist, wird auf mm umgerechnet.
    converted_unit_cols: List[str] = []
    for col in ['Länge_mm', 'Breite_mm', 'Höhe_mm']:
        source_name = str(source_by_target.get(col, col)).strip().lower()
        explicit_mm = 'mm' in source_name
        positive_values = pd.to_numeric(df[col], errors='coerce')
        positive_values = positive_values[positive_values > 0]
        if not positive_values.empty and not explicit_mm:
            # Für Holzbauteile sind Werte wie 10.3 oder 1.2 praktisch Meter.
            # Werte wie 120/200/240 bleiben mm.
            if float(positive_values.median()) <= 50.0 and float(positive_values.max()) <= 100.0:
                df[col] = df[col] * 1000.0
                converted_unit_cols.append(col.replace('_mm', ''))
    if converted_unit_cols:
        messages.append('Excel-Masseinheit erkannt: ' + ', '.join(converted_unit_cols) + ' wurde von m auf mm umgerechnet.')

    # STK/Stückzahl als echte Anzahl einlesen. Bei STK > 1 werden mehrere Verladeeinheiten erzeugt.
    if (df['Stück'] > 1).any():
        expanded_rows: List[pd.Series] = []
        for _, base_row in df.iterrows():
            qty = max(1, int(base_row.get('Stück', 1)))
            for piece_idx in range(qty):
                row = base_row.copy()
                if qty > 1:
                    base_no = str(row.get('Bauteilnummer', '')).strip() or str(row.get('Pak/Unit', '')).strip() or str(row.get('Name', '')).strip()
                    row['Bauteilnummer'] = f'{base_no}-{piece_idx + 1}' if base_no else ''
                expanded_rows.append(row)
        df = pd.DataFrame(expanded_rows).reset_index(drop=True)
        df['Index'] = range(1, len(df) + 1)
        messages.append('STK/Stückzahl wurde berücksichtigt und in einzelne Verladeeinheiten aufgelöst.')

    missing_dims = df[(df['Länge_mm'] <= 0) | (df['Breite_mm'] <= 0) | (df['Höhe_mm'] <= 0)]
    if not missing_dims.empty:
        messages.append(f'{len(missing_dims)} Zeile(n) haben fehlende Länge/Breite/Höhe und werden trotzdem angezeigt, können aber evtl. nicht verladen werden.')

    # Volumen/Gewicht bei Bedarf berechnen.
    calc_volume = (df['Länge_mm'] * df['Breite_mm'] * df['Höhe_mm']) / 1_000_000_000
    df.loc[df['Volumen_m3'] <= 0, 'Volumen_m3'] = calc_volume[df['Volumen_m3'] <= 0]
    df.loc[df['Gewicht_kg'] <= 0, 'Gewicht_kg'] = df.loc[df['Gewicht_kg'] <= 0, 'Volumen_m3'] * float(density_kg_m3)

    # Pflichttexte auffüllen.
    df['Name'] = df['Name'].astype(str).replace({'nan': ''})
    df['Bauteilnummer'] = df['Bauteilnummer'].astype(str).replace({'nan': ''})
    for idx in df.index:
        if not str(df.at[idx, 'Bauteilnummer']).strip():
            fallback = (
                str(df.at[idx, 'Pak/Unit']).strip()
                or str(df.at[idx, 'Name']).strip()
                or str(int(safe_number(df.at[idx, 'Index'], idx + 1)))
            )
            df.at[idx, 'Bauteilnummer'] = fallback
        if not str(df.at[idx, 'Name']).strip():
            df.at[idx, 'Name'] = str(df.at[idx, 'Bauteilnummer']).strip()

    # Gewünschte Standardspalten zuerst, Zusatzattribute danach.
    extra_cols = [c for c in df.columns if c not in required_order]
    df = df[required_order + extra_cols]
    messages.append('Bauteile wurden aus Excel geladen.')
    return df, messages


def swap_part_width_height(parts_df: pd.DataFrame, density_kg_m3: float = 500.0) -> pd.DataFrame:
    """Tauscht Breite und Höhe der Bauteile nach dem Einlesen.

    Zweck: Manche BVX-Dateien liefern DimensionY/DimensionZ für die Verladung
    vertauscht. Diese Korrektur passiert vor Sortierung, Bundbildung und Verladung.
    """
    if parts_df is None or parts_df.empty:
        return parts_df
    if 'Breite_mm' not in parts_df.columns or 'Höhe_mm' not in parts_df.columns:
        return parts_df

    df = parts_df.copy()
    old_width = df['Breite_mm'].copy()
    df['Breite_mm'] = pd.to_numeric(df['Höhe_mm'], errors='coerce').fillna(0.0)
    df['Höhe_mm'] = pd.to_numeric(old_width, errors='coerce').fillna(0.0)

    if {'Länge_mm', 'Breite_mm', 'Höhe_mm'}.issubset(df.columns):
        calc_volume = (
            pd.to_numeric(df['Länge_mm'], errors='coerce').fillna(0.0)
            * pd.to_numeric(df['Breite_mm'], errors='coerce').fillna(0.0)
            * pd.to_numeric(df['Höhe_mm'], errors='coerce').fillna(0.0)
        ) / 1_000_000_000
        df['Volumen_m3'] = calc_volume
        df['Gewicht_kg'] = calc_volume * float(density_kg_m3)

    df['Abmessung_Korrektur'] = 'Breite/Höhe getauscht'
    return df

def _available_bvx_meta_fields(parts_df: pd.DataFrame) -> List[str]:
    """Felder, die sinnvoll für Kopf-/Projektdaten auswählbar sind."""
    if parts_df is None or parts_df.empty:
        return []
    fields: List[str] = []
    for col in parts_df.columns:
        if col in {'Index', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Volumen_m3', 'Gewicht_kg'}:
            continue
        try:
            values = parts_df[col].dropna().astype(str).str.strip()
            values = values[(values != '') & (values.str.lower() != 'nan')]
            if len(values) > 0:
                fields.append(col)
        except Exception:
            pass
    return fields


def _default_attr_index(options: List[str], preferred: List[str]) -> int:
    lower_map = {str(opt).lower(): i for i, opt in enumerate(options)}
    for pref in preferred:
        idx = lower_map.get(pref.lower())
        if idx is not None:
            return idx
    for pref in preferred:
        for i, opt in enumerate(options):
            if pref.lower() in str(opt).lower():
                return i
    return 0


def _unique_display_values_from_field(parts_df: pd.DataFrame, field: str, max_values: int = 6) -> str:
    """Nimmt die eindeutigen Werte eines BVX-Feldes für Kopfbereiche."""
    if parts_df is None or parts_df.empty or not field or field == 'Manuell' or field not in parts_df.columns:
        return ''
    values: List[str] = []
    for value in parts_df[field].tolist():
        text = _format_label_value(value)
        if text and text not in values:
            values.append(text)
        if len(values) >= max_values:
            break
    return ', '.join(values)


def sort_parts_dataframe(
    df: pd.DataFrame,
    main_attr: str,
    main_asc: bool,
    second_attr: str,
    second_asc: bool,
    extra_sort_attrs: Optional[List[Tuple[str, bool]]] = None,
) -> pd.DataFrame:
    """Sortiert Bauteile mit Hauptattribut und mehreren Nebenattributen.

    V84:
    Zusätzlich zum bisherigen Nebenattribut können weitere Nebenattribute
    nacheinander ergänzt werden. Reihenfolge bleibt stabil und eindeutig.
    """
    sort_cols = []
    sort_ascending = []

    def add_sort(attr: str, asc: bool) -> None:
        if attr and attr != 'Keine' and attr in df.columns and attr not in sort_cols:
            sort_cols.append(attr)
            sort_ascending.append(bool(asc))

    add_sort(main_attr, main_asc)
    add_sort(second_attr, second_asc)
    for attr, asc in (extra_sort_attrs or []):
        add_sort(attr, asc)

    if not sort_cols:
        return df.copy()

    result = df.copy()

    # Natürliche Sortierung: Textwerte mit Zahlen werden wie Zahlen sortiert
    # (1, 2, 10 statt 1, 10, 2). Die Sortierung bleibt stabil und läuft
    # weiterhin Hauptattribut -> Nebenattribute. Leere Werte bleiben hinten.
    helper_cols: List[str] = []
    specs: List[Tuple[str, str, str, bool]] = []
    for idx, (col, asc) in enumerate(zip(sort_cols, sort_ascending)):
        key_col = f'__sort_key_{idx}'
        empty_col = f'__sort_empty_{idx}'
        result[empty_col] = result[col].apply(lambda v: _format_label_value(v) == '')
        if pd.api.types.is_numeric_dtype(result[col]):
            result[key_col] = pd.to_numeric(result[col], errors='coerce')
        else:
            result[key_col] = result[col].apply(_natural_sort_text)
        helper_cols.extend([key_col, empty_col])
        specs.append((empty_col, key_col, col, bool(asc)))

    for empty_col, key_col, _col, asc in reversed(specs):
        result = result.sort_values(by=[empty_col, key_col], ascending=[True, asc], kind='stable')

    return result.drop(columns=helper_cols, errors='ignore').reset_index(drop=True)


# =============================================================================
# Verladeplanung
# =============================================================================

def yes_no_to_bool(value: Any) -> bool:
    """Wandelt JA/NEIN, True/False, 1/0 robust in Bool."""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    if isinstance(value, (int, float)) and not pd.isna(value):
        return value != 0
    text = str(value).strip().lower()
    return text in {'ja', 'j', 'yes', 'y', 'true', 'wahr', '1', 'x'}


def _now_europe_zurich() -> datetime:
    """Lokale Zeit für Schweiz / Mitteleuropa."""
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo('Europe/Zurich'))
        except Exception:
            pass
    return datetime.now()

def safe_number(value: Any, default: float = 0.0) -> float:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return default
    try:
        return float(str(value).replace(',', '.'))
    except (TypeError, ValueError):
        return default


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Entfernt unsichtbare Leerzeichen aus Excel-Spaltennamen."""
    result = df.copy()
    result.columns = [str(col).strip().replace('\n', ' ') for col in result.columns]
    return result


def get_transport_presets() -> Dict[str, List[Dict[str, Any]]]:
    """Fallback-Stammdaten, falls keine Excel-Vorlage geladen wird."""
    return {
        'LKW solo': [
            {'Freigabe': True, 'Pritsche': 'LKW', 'Pritschenname': 'LKW', 'Fuhrenoption': 'LKW solo', 'Pritschen_Reihenfolge': 1,
             'Länge_mm': 9300, 'Breite_mm': 2450, 'Max_Höhe_mm': 2600, 'Überhang_vorne_mm': 0,
             'Überhang_hinten_mm': 300, 'Max_Gewicht_kg': 15000, 'Eigengewicht_Pritsche_kg': 0, 'Kantholz_erste_Lage_mm': 80,
             'Einlage_zwischen_Lagen_mm': 40, 'Einlage_allgemein_mm': 0, 'Drehen_90_erlaubt': False},
        ],
        'LKW mit Anhänger': [
            {'Freigabe': True, 'Pritsche': 'LKW', 'Pritschenname': 'LKW', 'Fuhrenoption': 'LKW mit Anhänger', 'Pritschen_Reihenfolge': 1,
             'Länge_mm': 9300, 'Breite_mm': 2450, 'Max_Höhe_mm': 2600, 'Überhang_vorne_mm': 0,
             'Überhang_hinten_mm': 300, 'Max_Gewicht_kg': 15000, 'Eigengewicht_Pritsche_kg': 0, 'Kantholz_erste_Lage_mm': 80,
             'Einlage_zwischen_Lagen_mm': 40, 'Einlage_allgemein_mm': 0, 'Drehen_90_erlaubt': False},
            {'Freigabe': True, 'Pritsche': 'Anhänger', 'Pritschenname': 'Anhänger', 'Fuhrenoption': 'LKW mit Anhänger', 'Pritschen_Reihenfolge': 2,
             'Länge_mm': 8200, 'Breite_mm': 2450, 'Max_Höhe_mm': 2600, 'Überhang_vorne_mm': 0,
             'Überhang_hinten_mm': 300, 'Max_Gewicht_kg': 12000, 'Eigengewicht_Pritsche_kg': 0, 'Kantholz_erste_Lage_mm': 80,
             'Einlage_zwischen_Lagen_mm': 40, 'Einlage_allgemein_mm': 0, 'Drehen_90_erlaubt': False},
        ],
        'Anhängerzug': [
            {'Freigabe': True, 'Pritsche': 'LKW', 'Pritschenname': 'LKW', 'Fuhrenoption': 'Anhängerzug', 'Pritschen_Reihenfolge': 1,
             'Länge_mm': 7600, 'Breite_mm': 2450, 'Max_Höhe_mm': 2600, 'Überhang_vorne_mm': 0,
             'Überhang_hinten_mm': 300, 'Max_Gewicht_kg': 12000, 'Eigengewicht_Pritsche_kg': 0, 'Kantholz_erste_Lage_mm': 80,
             'Einlage_zwischen_Lagen_mm': 40, 'Einlage_allgemein_mm': 0, 'Drehen_90_erlaubt': False},
            {'Freigabe': True, 'Pritsche': 'Anhänger', 'Pritschenname': 'Anhänger', 'Fuhrenoption': 'Anhängerzug', 'Pritschen_Reihenfolge': 2,
             'Länge_mm': 8200, 'Breite_mm': 2450, 'Max_Höhe_mm': 2600, 'Überhang_vorne_mm': 0,
             'Überhang_hinten_mm': 300, 'Max_Gewicht_kg': 12000, 'Eigengewicht_Pritsche_kg': 0, 'Kantholz_erste_Lage_mm': 80,
             'Einlage_zwischen_Lagen_mm': 40, 'Einlage_allgemein_mm': 0, 'Drehen_90_erlaubt': False},
        ],
        'Tiefbettauflieger': [
            {'Freigabe': True, 'Pritsche': 'Tiefbett', 'Pritschenname': 'Tiefbett', 'Fuhrenoption': 'Tiefbettauflieger', 'Pritschen_Reihenfolge': 1,
             'Länge_mm': 13000, 'Breite_mm': 2550, 'Max_Höhe_mm': 3200, 'Überhang_vorne_mm': 500,
             'Überhang_hinten_mm': 1000, 'Max_Gewicht_kg': 24000, 'Eigengewicht_Pritsche_kg': 0, 'Kantholz_erste_Lage_mm': 100,
             'Einlage_zwischen_Lagen_mm': 40, 'Einlage_allgemein_mm': 0, 'Drehen_90_erlaubt': True},
        ],
    }


def read_transport_config_excel(uploaded_excel) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any], List[str]]:
    """Liest die Excel-Stammdaten für Fuhrenoptionen, Pritschen und Standards."""
    messages: List[str] = []
    standards: Dict[str, Any] = {
        'Holzdichte': 500.0,
        'Max_Bundgewicht': 1000.0,
        'Standard_Kantholz_erste_Lage': 80.0,
        'Standard_Einlage_zwischen_Lagen': 40.0,
        'Standard_Einlage_allgemein': 0.0,
        'Längenversatz_je_Lage': 100.0,
        'Abstand_zwischen_Einheiten': 0.0,
        'Sichtseite_nach_unten': 'JA',
        'Plane_Folie': 'JA',
    }

    if uploaded_excel is None:
        options = pd.DataFrame([
            {'Freigegeben': True, 'Priorität': 1, 'Fuhrenoption': 'LKW solo', 'Wiederholen_bis_alles_verladen': True, 'Strategie': 'Variante A'},
        ])
        preset = get_transport_presets()['LKW solo']
        pritschen = pd.DataFrame(preset)
        return options, pritschen, standards, ['Keine Excel-Stammdaten geladen. Fallback LKW solo wird verwendet.']

    try:
        xls = pd.ExcelFile(uploaded_excel)
        options_raw = normalize_columns(pd.read_excel(xls, sheet_name='Fuhrenoptionen'))
        pritschen_raw = normalize_columns(pd.read_excel(xls, sheet_name='Pritschen'))
        standards_raw = normalize_columns(pd.read_excel(xls, sheet_name='Standards'))
    except Exception as exc:
        preset = get_transport_presets()['LKW solo']
        options = pd.DataFrame([
            {'Freigegeben': True, 'Priorität': 1, 'Fuhrenoption': 'LKW solo', 'Wiederholen_bis_alles_verladen': True, 'Strategie': 'Variante A'},
        ])
        pritschen = pd.DataFrame(preset)
        return options, pritschen, standards, [f'Excel konnte nicht gelesen werden: {exc}. Fallback LKW solo wird verwendet.']

    if {'Parameter', 'Wert'}.issubset(set(standards_raw.columns)):
        for _, row in standards_raw.dropna(how='all').iterrows():
            key = str(row.get('Parameter', '')).strip()
            if not key:
                continue
            value = row.get('Wert')
            if key in ['Sichtseite_nach_unten', 'Plane_Folie']:
                standards[key] = value
            else:
                standards[key] = safe_number(value, standards.get(key, 0.0))

    options = options_raw.dropna(how='all').copy()
    needed_options = ['Freigegeben', 'Priorität', 'Fuhrenoption']
    for col in needed_options:
        if col not in options.columns:
            options[col] = ''
    options = options[options['Fuhrenoption'].notna() & (options['Fuhrenoption'].astype(str).str.strip() != '')].copy()
    options['Freigegeben'] = options['Freigegeben'].apply(yes_no_to_bool)
    options['Priorität'] = options['Priorität'].apply(lambda v: int(safe_number(v, 999)))
    if 'Wiederholen_bis_alles_verladen' not in options.columns:
        options['Wiederholen_bis_alles_verladen'] = True
    options['Wiederholen_bis_alles_verladen'] = options['Wiederholen_bis_alles_verladen'].apply(yes_no_to_bool)
    if 'Strategie' not in options.columns:
        options['Strategie'] = 'Variante A'

    p = pritschen_raw.dropna(how='all').copy()
    rename_map = {
        'Pritschenname': 'Pritschenname',
        'Max_Ladehöhe_mm': 'Max_Höhe_mm',
        'Max_Höhe_mm': 'Max_Höhe_mm',
        'Aktiv': 'Freigabe',
        'Drehen_90_erlaubt': 'Drehen_90_erlaubt',
        'Runge': 'Runge_aktiv',
        'Runge_aktiv': 'Runge_aktiv',
        'Rungendicke_mm': 'Rungendicke_mm',
        'Rungenhöhe_mm': 'Rungenhoehe_mm',
        'Rungenhoehe_mm': 'Rungenhoehe_mm',
    }
    p = p.rename(columns={k: v for k, v in rename_map.items() if k in p.columns})

    required_cols = [
        'Fuhrenoption', 'Pritschen_Reihenfolge', 'Pritschenname', 'Freigabe', 'Länge_mm', 'Breite_mm',
        'Max_Höhe_mm', 'Max_Gewicht_kg', 'Eigengewicht_Pritsche_kg', 'Überhang_vorne_mm', 'Überhang_hinten_mm',
        'Kantholz_erste_Lage_mm', 'Einlage_zwischen_Lagen_mm', 'Einlage_allgemein_mm', 'Drehen_90_erlaubt',
        'Runge_aktiv', 'Rungendicke_mm', 'Rungenhoehe_mm'
    ]
    for col in required_cols:
        if col not in p.columns:
            p[col] = ''

    p = p[p['Fuhrenoption'].notna() & (p['Fuhrenoption'].astype(str).str.strip() != '')].copy()
    p['Freigabe'] = p['Freigabe'].apply(yes_no_to_bool)
    p['Drehen_90_erlaubt'] = p['Drehen_90_erlaubt'].apply(yes_no_to_bool)
    p['Runge_aktiv'] = p['Runge_aktiv'].apply(yes_no_to_bool)
    p['Pritschen_Reihenfolge'] = p['Pritschen_Reihenfolge'].apply(lambda v: int(safe_number(v, 999)))
    for col in ['Länge_mm', 'Breite_mm', 'Max_Höhe_mm', 'Max_Gewicht_kg', 'Eigengewicht_Pritsche_kg', 'Überhang_vorne_mm', 'Überhang_hinten_mm', 'Kantholz_erste_Lage_mm', 'Einlage_zwischen_Lagen_mm', 'Einlage_allgemein_mm', 'Rungendicke_mm', 'Rungenhoehe_mm']:
        p[col] = p[col].apply(lambda v: safe_number(v, 0.0))
    p['Pritsche'] = p['Pritschenname'].astype(str)

    if options.empty:
        messages.append('Keine gültigen Fuhrenoptionen in der Excel gefunden.')
    if p.empty:
        messages.append('Keine gültigen Pritschen in der Excel gefunden.')
    return options, p, standards, messages


def make_bundle_signature(
    row: pd.Series,
    same_height: bool = False,
    same_width: bool = False,
    same_quality: bool = False,
    same_profile: bool = False,
    same_attrs: Optional[List[str]] = None,
) -> Tuple[Any, ...]:
    """Signatur für Bundbildung.

    V88: Zusätzlich zu den alten Fix-Checks können beliebige Attribute wie bei
    der Sortierung ausgewählt werden. Die alten Parameter bleiben als Fallback,
    damit bestehende Aufrufe stabil bleiben.
    """
    signature: List[Any] = []
    selected_attrs = [str(a).strip() for a in (same_attrs or []) if str(a).strip()]
    if selected_attrs:
        for attr in selected_attrs:
            signature.append(_format_label_value(row.get(attr)))
        return tuple(signature)

    if same_height:
        signature.append(row.get('Höhe_mm'))
    if same_width:
        signature.append(row.get('Breite_mm'))
    if same_quality:
        signature.append(row.get('Qualität'))
    if same_profile:
        signature.append(row.get('Profil'))
    return tuple(signature)


def _format_label_value(value: Any) -> str:
    """Formatiert Werte für die Anzeige in Ansichten und Pritschenplan."""
    if value is None:
        return ''
    try:
        if pd.isna(value):
            return ''
    except Exception:
        pass
    if isinstance(value, (int, float)):
        val = float(value)
        if abs(val - round(val)) < 0.001:
            return str(int(round(val)))
        return f'{val:.2f}'.rstrip('0').rstrip('.')
    text = str(value).strip()
    if text.lower() == 'nan':
        return ''
    return text


def _natural_sort_text(value: Any) -> str:
    """Textsortierung mit Zahlen natürlich behandeln: 1, 2, 10 statt 1, 10, 2."""
    text = _format_label_value(value)
    if not text:
        return ''
    parts = re.split(r'(\d+)', str(text))
    out: List[str] = []
    for part in parts:
        if not part:
            continue
        if part.isdigit():
            out.append(part.zfill(18))
        else:
            out.append(part.lower())
    return ''.join(out)


def _compact_bundle_id(value: Any) -> str:
    """B001 -> B1, B010 -> B10. Andere IDs bleiben erhalten."""
    raw = str(value or '').strip()
    if not raw:
        return ''
    m = re.match(r'^B0*(\d+)$', raw, flags=re.IGNORECASE)
    if m:
        return f'B{int(m.group(1))}'
    return raw


def _bundle_display_tag(row: pd.Series) -> str:
    """Kurze Bundbeschriftung für reduzierte Verladeplan-Anzeige."""
    tag = _compact_bundle_id(row.get('Einheit_ID', ''))
    if tag:
        return tag
    label = _format_label_value(row.get('Ansicht_Label'))
    return label or _format_label_value(row.get('Bauteile')) or 'Bund'


def _project_meta_bool(project_meta: Optional[Dict[str, Any]], key: str, default: bool = False) -> bool:
    if not project_meta or key not in project_meta:
        return bool(default)
    return yes_no_to_bool(project_meta.get(key))


def _part_display_label(row: pd.Series, label_attr: str) -> str:
    """Liefert die separat gewählte Beschriftung für Plan, Ansicht und BSD."""
    attr = str(label_attr or '').strip()
    if attr in ['Bauteilnummer + Pak/Unit', 'Bauteilnummer + Pak']:
        a = _format_label_value(row.get('Bauteilnummer'))
        b = _format_label_value(row.get('Pak/Unit', row.get('Pak', row.get('Unit'))))
        label = ' / '.join([v for v in [a, b] if v])
    elif attr == 'Bauteilnummer + Name':
        a = _format_label_value(row.get('Bauteilnummer'))
        b = _format_label_value(row.get('Name'))
        label = ' / '.join([v for v in [a, b] if v])
    elif attr == 'Name + Pak/Unit':
        a = _format_label_value(row.get('Name'))
        b = _format_label_value(row.get('Pak/Unit', row.get('Pak', row.get('Unit'))))
        label = ' / '.join([v for v in [a, b] if v])
    else:
        label = _format_label_value(row.get(attr)) if attr else ''

    if not label:
        label = _format_label_value(row.get('Bauteilnummer'))
    if not label:
        label = _format_label_value(row.get('Name'))
    return label or 'Bauteil'


def _unique_options(values: List[str]) -> List[str]:
    seen = set()
    out: List[str] = []
    for value in values:
        value = str(value or '').strip()
        if not value or value in seen:
            continue
        seen.add(value)
        out.append(value)
    return out


def build_loading_units(
    sorted_parts: pd.DataFrame,
    max_bundle_weight: float,
    use_bundles: bool,
    bundle_spacer_height: float,
    general_spacer_height: float,
    same_height: bool,
    same_width: bool,
    same_quality: bool,
    same_profile: bool,
    label_attr: str = 'Bauteilnummer',
    same_attrs: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Erzeugt Verladeeinheiten: einzelnes Bauteil oder Bund.

    V84:
    - Wenn ein gleichartiger Bund am Gewichtsende "unschön" abbrechen würde,
      wird die letzte Bundgruppe lokal neu aufgeteilt.
    - Ziel: weniger kleine Restbunde und weniger Löcher auf der Pritsche.
    """
    if sorted_parts.empty:
        return pd.DataFrame()

    bundle_same_attrs = [str(a).strip() for a in (same_attrs or []) if str(a).strip() and str(a).strip() in sorted_parts.columns]
    units: List[Dict[str, Any]] = []

    def _bundle_attr_text(bundle_rows: List[pd.Series]) -> str:
        if not bundle_same_attrs or not bundle_rows:
            return ''
        first = bundle_rows[0]
        return '; '.join(f'{attr}: {_format_label_value(first.get(attr))}' for attr in bundle_same_attrs)

    def _rows_to_unit(bundle_rows: List[pd.Series]) -> Dict[str, Any]:
        count = len(bundle_rows)
        length = max(float(r['Länge_mm']) for r in bundle_rows)
        width = max(float(r['Breite_mm']) for r in bundle_rows)
        internal_spacer = general_spacer_height if general_spacer_height > 0 else 0.0
        height = sum(float(r['Höhe_mm']) for r in bundle_rows) + max(0, count - 1) * internal_spacer
        volume = sum(float(r['Volumen_m3']) for r in bundle_rows)
        weight = sum(float(r['Gewicht_kg']) for r in bundle_rows)
        part_labels = [str(r.get('Bauteilnummer') or r.get('Name')) for r in bundle_rows]
        view_labels = [_part_display_label(r, label_attr) for r in bundle_rows]
        view_list = '|'.join(view_labels)
        if len(view_labels) <= 3:
            view_label = ', '.join(view_labels)
        else:
            view_label = ', '.join(view_labels[:3]) + ' ...'
        part_lengths = [str(float(r['Länge_mm'])) for r in bundle_rows]
        part_widths = [str(float(r['Breite_mm'])) for r in bundle_rows]
        part_heights = [str(float(r['Höhe_mm'])) for r in bundle_rows]
        return {
            'Einheit_ID': f'B{len(units) + 1:03d}',
            'Typ': 'Bund' if count > 1 else 'Bauteil',
            'Anzahl_Bauteile': count,
            'Bauteile': ', '.join(part_labels),
            'Bauteile_Liste': '|'.join(part_labels),
            'Ansicht_Attribut': label_attr,
            'Ansicht_Label': view_label,
            'Ansicht_Liste': view_list,
            'Bund_Attribute': _bundle_attr_text(bundle_rows),
            'Einzellängen_mm': '|'.join(part_lengths),
            'Einzelbreiten_mm': '|'.join(part_widths),
            'Einzelhöhen_mm': '|'.join(part_heights),
            'Einlage_allgemein_mm': float(general_spacer_height),
            'Bundeinlage_mm': float(bundle_spacer_height),
            'Länge_mm': length,
            'Breite_mm': width,
            'Höhe_mm': height,
            'Volumen_m3': volume,
            'Gewicht_kg': weight,
            'Warnung': 'über max. Bundgewicht' if weight > max_bundle_weight else '',
        }

    def _flush_rows(bundle_rows: List[pd.Series]) -> None:
        if not bundle_rows:
            return
        units.append(_rows_to_unit(bundle_rows))

    def _best_local_split(rows: List[pd.Series]) -> Optional[Tuple[List[pd.Series], List[pd.Series]]]:
        if len(rows) < 2:
            return None
        weights = [float(r['Gewicht_kg']) for r in rows]
        best = None
        total = len(rows)
        for cut in range(1, total):
            left = rows[:cut]
            right = rows[cut:]
            wl = sum(float(r['Gewicht_kg']) for r in left)
            wr = sum(float(r['Gewicht_kg']) for r in right)
            if wl > max_bundle_weight or wr > max_bundle_weight:
                continue
            # Möglichst ähnlich viele Bauteile und ähnliche Gewichte.
            score = abs(len(left) - len(right)) * 100000 + abs(wl - wr)
            # Kleine Restbunde vermeiden.
            min_count = min(len(left), len(right))
            if min_count == 1:
                score += 50000
            if best is None or score < best[0]:
                best = (score, left, right)
        return (best[1], best[2]) if best is not None else None

    if not use_bundles:
        for idx, row in sorted_parts.iterrows():
            default_label = str(row.get('Bauteilnummer') or row.get('Name'))
            view_label = _part_display_label(row, label_attr)
            units.append({
                'Einheit_ID': f'E{idx + 1:03d}',
                'Typ': 'Bauteil',
                'Anzahl_Bauteile': 1,
                'Bauteile': default_label,
                'Bauteile_Liste': default_label,
                'Ansicht_Attribut': label_attr,
                'Ansicht_Label': view_label,
                'Ansicht_Liste': view_label,
                'Bund_Attribute': '',
                'Einzellängen_mm': str(row['Länge_mm']),
                'Einzelbreiten_mm': str(row['Breite_mm']),
                'Einzelhöhen_mm': str(row['Höhe_mm']),
                'Einlage_allgemein_mm': float(general_spacer_height),
                'Bundeinlage_mm': float(bundle_spacer_height),
                'Länge_mm': row['Länge_mm'],
                'Breite_mm': row['Breite_mm'],
                'Höhe_mm': row['Höhe_mm'],
                'Volumen_m3': row['Volumen_m3'],
                'Gewicht_kg': row['Gewicht_kg'],
                'Warnung': 'über max. Bundgewicht' if row['Gewicht_kg'] > max_bundle_weight else '',
            })
        return pd.DataFrame(units)

    current_rows: List[pd.Series] = []
    current_weight = 0.0
    current_signature: Optional[Tuple[Any, ...]] = None

    for _, row in sorted_parts.iterrows():
        row_weight = float(row['Gewicht_kg'])
        row_signature = make_bundle_signature(row, same_height, same_width, same_quality, same_profile, bundle_same_attrs)
        signature_break = current_signature is not None and row_signature != current_signature
        weight_break = current_rows and (current_weight + row_weight > max_bundle_weight)

        if signature_break:
            _flush_rows(current_rows)
            current_rows = []
            current_weight = 0.0
            current_signature = None

        elif weight_break:
            # Gleichartige Gruppe lokal besser aufteilen, statt einen sehr kleinen Restbund zu erzeugen.
            candidate_rows = list(current_rows) + [row]
            split = _best_local_split(candidate_rows)
            if split is not None:
                left_rows, right_rows = split
                _flush_rows(left_rows)
                current_rows = list(right_rows)
                current_weight = sum(float(r['Gewicht_kg']) for r in current_rows)
                current_signature = row_signature if current_rows else None
                continue
            else:
                _flush_rows(current_rows)
                current_rows = []
                current_weight = 0.0
                current_signature = None

        current_rows.append(row)
        current_weight += row_weight
        current_signature = row_signature

    _flush_rows(current_rows)
    return pd.DataFrame(units)


def init_platform_state(row: pd.Series, base_wood_height: float, layer_spacer_height: float, gap_length: float) -> Dict[str, Any]:
    base_height = safe_number(row.get('Kantholz_erste_Lage_mm'), base_wood_height)
    layer_height = safe_number(row.get('Einlage_zwischen_Lagen_mm'), layer_spacer_height)
    return {
        'Fuhre_Nr': int(row.get('Fuhre_Nr', 1)) if not pd.isna(row.get('Fuhre_Nr', 1)) else 1,
        'Fuhrenoption': str(row.get('Fuhrenoption', '')),
        'Pritschenname': str(row.get('Pritschenname', row.get('Pritsche', 'Pritsche'))),
        'Pritsche': str(row['Pritsche']),
        'Länge_mm': float(row['Länge_mm']),
        'Breite_mm': float(row['Breite_mm']),
        'Max_Höhe_mm': float(row['Max_Höhe_mm']),
        'Überhang_vorne_mm': float(row['Überhang_vorne_mm']),
        'Überhang_hinten_mm': float(row['Überhang_hinten_mm']),
        'Max_Gewicht_kg': float(row['Max_Gewicht_kg']),
        'Eigengewicht_Pritsche_kg': float(row.get('Eigengewicht_Pritsche_kg', 0.0) or 0.0),
        'Eff_Länge_mm': float(row['Länge_mm']) + float(row['Überhang_vorne_mm']) + float(row['Überhang_hinten_mm']),
        'base_wood_height': float(base_height),
        'layer_spacer_height': float(layer_height),
        'general_spacer_height': float(row.get('Einlage_allgemein_mm', 0.0) or 0.0),
        'gap_length': float(gap_length),
        'allow_rotation_platform': yes_no_to_bool(row.get('Drehen_90_erlaubt', False)),
        'Runge_aktiv': yes_no_to_bool(row.get('Runge_aktiv', False)),
        'Rungendicke_mm': safe_number(row.get('Rungendicke_mm'), 120.0),
        'Rungenhoehe_mm': safe_number(row.get('Rungenhoehe_mm', row.get('Rungenhöhe_mm')), 2500.0),
        'current_x': 0.0,
        'current_y': 0.0,
        'current_z': float(base_height),
        'row_max_width': 0.0,
        'layer_max_height': 0.0,
        'used_length': 0.0,
        'used_width': 0.0,
        'used_height': float(base_height),
        'total_weight': 0.0,
        'current_layer_has_bundle': False,
        'prevent_wide_on_narrow': yes_no_to_bool(row.get('Breite_Bund_auf_schmal_verhindern', True)),
        'min_support_width_ratio': max(0.0, min(1.0, safe_number(row.get('Mindest_Stützbreite_%', row.get('Mindest_Stuetzbreite_%')), 35.0) / 100.0)),
        'consider_generated_supports': yes_no_to_bool(row.get('Auflager_bei_Verladeplanung_beruecksichtigen', False)),
        'support_planning_mode': str(row.get('Auflager_Strenge', 'Nur notwendige Auflager') or 'Nur notwendige Auflager'),
        'placements': [],
    }


def _runge_zone(state: Dict[str, Any]) -> Tuple[float, float]:
    platform_width = float(state.get('Breite_mm', 0.0))
    center = platform_width / 2.0
    thickness = max(0.0, float(state.get('Rungendicke_mm', 120.0)))
    return center - thickness / 2.0, center + thickness / 2.0


def _crosses_runge_zone(state: Dict[str, Any], y: float, width: float) -> bool:
    if not bool(state.get('Runge_aktiv', False)):
        return False
    left, right = _runge_zone(state)
    return (float(y) < right - 0.001) and (float(y) + float(width) > left + 0.001)


def _blocked_by_runge(state: Dict[str, Any], y: float, z: float, width: float) -> bool:
    """Runge blockiert die Pritschenmitte bis zur eingestellten Höhe/Länge.

    Unterhalb der Runge darf eine Einheit die Mittelzone nicht schneiden.
    Oberhalb der Runge darf wieder mittig/übergreifend verladen werden.
    """
    if not _crosses_runge_zone(state, y, width):
        return False
    runge_height = max(0.0, float(state.get('Rungenhoehe_mm', 2500.0)))
    return float(z) < runge_height - 0.001


def can_place(state: Dict[str, Any], x: float, y: float, z: float, length: float, width: float, height: float, weight: float) -> bool:
    if state['total_weight'] + weight + state.get('Eigengewicht_Pritsche_kg', 0.0) > state['Max_Gewicht_kg']:
        return False
    if x + length > state['Eff_Länge_mm']:
        return False
    if y + width > state['Breite_mm']:
        return False
    if z + height > state['Max_Höhe_mm']:
        return False
    if _blocked_by_runge(state, y, z, width):
        return False
    # V119: echte Bauteile/Bunde dürfen sich im Raum nicht überschneiden.
    if _collides_with_existing_real_load(state, x, y, z, length, width, height):
        return False
    # Physisch erzeugte Auflager duerfen auch durch spaeter platzierte
    # Bauteile nie durchdrungen werden (auch nicht auf einer anderen Bahn).
    if _collides_with_existing_physical_support(state, x, y, z, length, width, height):
        return False
    return True


def _real_load_placement_rows(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    rows: List[Dict[str, Any]] = []
    for row in state.get('placements', []) or []:
        if str(row.get('Typ', '')).strip() in helper_types:
            continue
        try:
            if row.get('X_mm') is None or row.get('Y_mm') is None or row.get('Z_mm') is None:
                continue
            rows.append(row)
        except Exception:
            continue
    return rows


# V119/V120: Geometrische Grundprüfung für echte Bauteile.
# Ziel: Bauteile dürfen sich in X/Y/Z nicht überschneiden. Damit werden Fälle wie
# BE 51/52/53 verhindert: gleiche Lage + überlappende Länge + gemeinsame Breite
# grösser als Pritschenbreite darf nicht als gültige Verladung entstehen.
def _is_real_load_type_value(value: Any) -> bool:
    return str(value or '').strip() not in {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}


def _axis_overlap_mm(a0: float, a1: float, b0: float, b1: float, tol: float = 1.0) -> float:
    try:
        return max(0.0, min(float(a1), float(b1)) - max(float(a0), float(b0)) - float(tol))
    except Exception:
        return 0.0


def _row_box_values(row: Any) -> Optional[Tuple[float, float, float, float, float, float]]:
    try:
        x0 = safe_number(row.get('X_mm'), 0.0)
        y0 = safe_number(row.get('Y_mm'), 0.0)
        z0 = safe_number(row.get('Z_mm'), 0.0)
        lx = safe_number(row.get('Länge_mm'), 0.0)
        by = safe_number(row.get('Breite_mm'), 0.0)
        hz = safe_number(row.get('Höhe_mm'), 0.0)
        if lx <= 0 or by <= 0 or hz <= 0:
            return None
        return x0, x0 + lx, y0, y0 + by, z0, z0 + hz
    except Exception:
        return None


def _boxes_overlap_3d(a: Tuple[float, float, float, float, float, float], b: Tuple[float, float, float, float, float, float], tol: float = 1.0) -> bool:
    ax0, ax1, ay0, ay1, az0, az1 = a
    bx0, bx1, by0, by1, bz0, bz1 = b
    return (
        _axis_overlap_mm(ax0, ax1, bx0, bx1, tol) > 0
        and _axis_overlap_mm(ay0, ay1, by0, by1, tol) > 0
        and _axis_overlap_mm(az0, az1, bz0, bz1, tol) > 0
    )


def _collides_with_existing_real_load(state: Dict[str, Any], x: float, y: float, z: float, length: float, width: float, height: float) -> bool:
    candidate = (float(x), float(x) + float(length), float(y), float(y) + float(width), float(z), float(z) + float(height))
    for existing in state.get('placements', []) or []:
        if not _is_real_load_type_value(existing.get('Typ', '')):
            continue
        box = _row_box_values(existing)
        if box is None:
            continue
        if _boxes_overlap_3d(candidate, box, tol=1.0):
            return True
    return False


def _collides_with_existing_physical_support(
    state: Dict[str, Any], x: float, y: float, z: float,
    length: float, width: float, height: float,
) -> bool:
    """Reject load units penetrating existing physical supports.

    Unlike the legacy real-load collision guard, this also checks Unterbau and
    real helper geometry. Tangential contact remains valid.
    """
    candidate = (
        float(x), float(x) + float(length),
        float(y), float(y) + float(width),
        float(z), float(z) + float(height),
    )
    physical_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    for existing in state.get('placements', []) or []:
        if str(existing.get('Typ', '')).strip() not in physical_types:
            continue
        box = _row_box_values(existing)
        if box is not None and _boxes_overlap_3d(candidate, box, tol=0.0):
            return True
    return False


def find_geometry_conflicts(placements_df: pd.DataFrame, platforms_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Findet echte X/Y/Z-Überschneidungen zwischen Bauteilen/Bunden."""
    cols = ['Typ', 'Pritsche', 'Einheit_ID', 'Warnung', 'Details']
    if placements_df is None or placements_df.empty:
        return pd.DataFrame(columns=cols)
    rows = placements_df.copy()
    if 'Pritsche' not in rows.columns:
        return pd.DataFrame(columns=cols)
    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm']:
        if col in rows.columns:
            rows[col] = pd.to_numeric(rows[col], errors='coerce')
    typ_series = rows.get('Typ', pd.Series(dtype=str)).astype(str)
    rows = rows[
        rows['X_mm'].notna()
        & rows['Y_mm'].notna()
        & rows['Z_mm'].notna()
        & rows['Länge_mm'].notna()
        & rows['Breite_mm'].notna()
        & rows['Höhe_mm'].notna()
        & typ_series.apply(_is_real_load_type_value)
        & rows['Pritsche'].astype(str).ne('NICHT VERLADEN')
    ].copy()
    if rows.empty:
        return pd.DataFrame(columns=cols)
    platform_width_lookup: Dict[str, float] = {}
    if platforms_df is not None and not platforms_df.empty and 'Pritsche' in platforms_df.columns:
        for _, pr in platforms_df.iterrows():
            platform_width_lookup[str(pr.get('Pritsche', ''))] = safe_number(pr.get('Breite_mm'), 0.0)
    warnings: List[Dict[str, Any]] = []
    for pname, grp in rows.groupby(rows['Pritsche'].astype(str), sort=False):
        # Each box is immutable within this check. Avoid pandas .loc and box
        # reconstruction for every pair; the same exact overlap rules apply.
        entries = [(row, _row_box_values(row)) for row in grp.to_dict('records')]
        for pos_i, (row_i, box_i) in enumerate(entries):
            if box_i is None:
                continue
            for row_j, box_j in entries[pos_i + 1:]:
                if box_j is None:
                    continue
                if not _boxes_overlap_3d(box_i, box_j, tol=1.0):
                    continue
                label_i = _format_label_value(row_i.get('Ansicht_Label')) or _format_label_value(row_i.get('Bauteile')) or _format_label_value(row_i.get('Einheit_ID'))
                label_j = _format_label_value(row_j.get('Ansicht_Label')) or _format_label_value(row_j.get('Bauteile')) or _format_label_value(row_j.get('Einheit_ID'))
                bx_overlap = _axis_overlap_mm(box_i[0], box_i[1], box_j[0], box_j[1], tol=0.0)
                by_span = max(box_i[3], box_j[3]) - min(box_i[2], box_j[2])
                p_width = platform_width_lookup.get(str(pname), 0.0)
                width_hint = f', Y-Spanne {by_span:.0f} mm'
                if p_width > 0:
                    width_hint += f' / Pritsche {p_width:.0f} mm'
                warnings.append({
                    'Typ': 'Breiten-/Kollisionsprüfung',
                    'Pritsche': pname,
                    'Einheit_ID': f'{label_i} / {label_j}',
                    'Warnung': 'Bauteile überschneiden sich geometrisch',
                    'Details': f'X-Überlappung {bx_overlap:.0f} mm{width_hint}; gleiche Raumlage prüfen',
                })
    return pd.DataFrame(warnings, columns=cols)


def resolve_x_collisions_by_layer(placements_df: pd.DataFrame, platforms_df: pd.DataFrame, gap_mm: float = 0.0) -> pd.DataFrame:
    """V120: Sicherheitsnetz gegen X/Y/Z-Kollisionen nach der Ausrichtung.

    Falls eine nachträgliche Zentrierung Bauteile in derselben Lage und mit
    überlappender Breite übereinander schiebt, werden die betroffenen realen
    Bauteile einer Z-Lage in X wieder hintereinander gelegt. Das verändert keine
    Reihenfolge und keine Y-/Z-Lage, sondern verhindert nur unmögliche Geometrie.
    Kann die Lage in der erlaubten Gesamtlänge nicht konfliktfrei abgelegt werden,
    bleibt sie unverändert und die Warnung aus find_geometry_conflicts zeigt den
    Fehler weiterhin.
    """
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()
    result = placements_df.copy()
    if 'Pritsche' not in result.columns:
        return result
    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm']:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    p_lookup = {str(r.get('Pritsche', '')): r for _, r in platforms_df.iterrows()}
    for pname, prow in p_lookup.items():
        eff_len = safe_number(prow.get('Länge_mm'), 0.0) + safe_number(prow.get('Überhang_vorne_mm'), 0.0) + safe_number(prow.get('Überhang_hinten_mm'), 0.0)
        if eff_len <= 0:
            continue
        mask_real = (
            result['Pritsche'].astype(str).eq(pname)
            & result['X_mm'].notna() & result['Y_mm'].notna() & result['Z_mm'].notna()
            & result['Länge_mm'].notna() & result['Breite_mm'].notna() & result['Höhe_mm'].notna()
            & ~result.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
        )
        if not mask_real.any():
            continue
        sub = result.loc[mask_real].copy()
        # nur gleiche Z-Unterkante/Lage betrachten; unterschiedliche Lagen dürfen übereinander liegen.
        for z_key, grp in sub.groupby(sub['Z_mm'].round(1), sort=False):
            idxs = grp.sort_values(['X_mm', 'Y_mm', 'Länge_mm'], ascending=[True, True, False], kind='stable').index.tolist()
            if len(idxs) < 2:
                continue
            # Test: gibt es in dieser Lage überhaupt echte Y- und X-Überlappungen?
            needs_fix = False
            for pos_i, i in enumerate(idxs):
                bi = _row_box_values(result.loc[i])
                if bi is None:
                    continue
                for j in idxs[pos_i+1:]:
                    bj = _row_box_values(result.loc[j])
                    if bj is None:
                        continue
                    # gleiche Lage: Z-Überlappung ist gegeben; relevant ist X+Y.
                    if _axis_overlap_mm(bi[0], bi[1], bj[0], bj[1], tol=1.0) > 0 and _axis_overlap_mm(bi[2], bi[3], bj[2], bj[3], tol=1.0) > 0:
                        needs_fix = True
                        break
                if needs_fix:
                    break
            if not needs_fix:
                continue
            # Betroffene Lage in X hintereinander legen, dabei Y/Z unverändert lassen.
            ordered = idxs
            x_cursor = min(float(result.loc[ordered[0], 'X_mm']), max(0.0, eff_len))
            new_x: Dict[Any, float] = {}
            for idx in ordered:
                lx = safe_number(result.loc[idx].get('Länge_mm'), 0.0)
                if lx <= 0:
                    continue
                new_x[idx] = x_cursor
                x_cursor += lx + max(0.0, float(gap_mm or 0.0))
            if not new_x:
                continue
            span0 = min(new_x.values())
            span1 = max(new_x[idx] + safe_number(result.loc[idx].get('Länge_mm'), 0.0) for idx in new_x)
            span = span1 - span0
            if span > eff_len + 0.1:
                # Nicht zwangsweise kaputt schieben: Warnung bleibt bestehen.
                continue
            # Lage als Block auf gültigen Bereich setzen.
            target0 = max(0.0, min(span0, eff_len - span))
            block_shift = target0 - span0
            for idx, xval in new_x.items():
                result.loc[idx, 'X_mm'] = round(xval + block_shift, 1)
                if 'Ebene' in result.columns:
                    v = str(result.loc[idx, 'Ebene'])
                    if 'Kollision X korrigiert' not in v:
                        result.loc[idx, 'Ebene'] = f'{v} / Kollision X korrigiert'
    return result

def _load_center_of_gravity_values_for_platform(placements_df: pd.DataFrame, platform: pd.Series) -> Dict[str, float]:
    """Schwerpunkt der echten Ladung über die gesamte Ladung inkl. Überhang."""
    rows = _load_dimension_rows_for_platform(placements_df, platform)
    base_len = safe_number(platform.get('Länge_mm'), 0.0)
    over_back = safe_number(platform.get('Überhang_hinten_mm'), 0.0)
    # Interner X-Bezug bleibt wie in der Verladung: X läuft von hinten nach vorne
    # innerhalb des erlaubten Ladebereichs. Für die Ausgabe wird zusätzlich ein
    # eindeutiger Bezug von vorne erzeugt: 0 = vorderes Ende der physischen Pritsche.
    platform_rear_x = over_back
    platform_front_x = over_back + base_len
    platform_center_x = platform_rear_x + base_len / 2.0 if base_len > 0 else 0.0
    platform_center_from_front = base_len / 2.0 if base_len > 0 else 0.0
    width = safe_number(platform.get('Breite_mm'), 0.0)
    platform_center_y = width / 2.0 if width > 0 else 0.0
    empty = {
        'Schwerpunkt_X_mm': 0.0,
        'Schwerpunkt_Y_mm': 0.0,
        'Pritschenmitte_X_mm': platform_center_x,
        'Pritschenmitte_Y_mm': platform_center_y,
        'Pritschenheck_X_mm': platform_rear_x,
        'Pritschenfront_X_mm': platform_front_x,
        'Schwerpunkt_X_ab_Vorne_mm': 0.0,
        'Pritschenmitte_ab_Vorne_mm': platform_center_from_front,
        'Schwerpunkt_Abstand_ab_Vorne_mm': 0.0,
        'Schwerpunkt_Abstand_X_mm': 0.0,
        'Schwerpunkt_Abstand_Y_mm': 0.0,
    }
    if rows is None or rows.empty:
        return empty
    weights = pd.to_numeric(rows.get('Gewicht_kg'), errors='coerce').fillna(0.0)
    if float(weights.sum()) <= 0:
        weights = pd.to_numeric(rows.get('Länge_mm'), errors='coerce').fillna(0.0) * pd.to_numeric(rows.get('Breite_mm'), errors='coerce').fillna(0.0)
    total_w = float(weights.sum())
    if total_w <= 0:
        return empty
    x_centers = pd.to_numeric(rows.get('X_mm'), errors='coerce').fillna(0.0) + pd.to_numeric(rows.get('Länge_mm'), errors='coerce').fillna(0.0) / 2.0
    y_centers = pd.to_numeric(rows.get('Y_mm'), errors='coerce').fillna(0.0) + pd.to_numeric(rows.get('Breite_mm'), errors='coerce').fillna(0.0) / 2.0
    sp_x = float((x_centers * weights).sum() / total_w)
    sp_y = float((y_centers * weights).sum() / total_w)
    sp_x_from_front = platform_front_x - sp_x if base_len > 0 else 0.0
    # Positiv bedeutet: Schwerpunkt liegt von vorne gemessen weiter hinten als die Pritschenmitte.
    sp_delta_from_front = sp_x_from_front - platform_center_from_front
    return {
        'Schwerpunkt_X_mm': sp_x,
        'Schwerpunkt_Y_mm': sp_y,
        'Pritschenmitte_X_mm': platform_center_x,
        'Pritschenmitte_Y_mm': platform_center_y,
        'Pritschenheck_X_mm': platform_rear_x,
        'Pritschenfront_X_mm': platform_front_x,
        'Schwerpunkt_X_ab_Vorne_mm': sp_x_from_front,
        'Pritschenmitte_ab_Vorne_mm': platform_center_from_front,
        'Schwerpunkt_Abstand_ab_Vorne_mm': sp_delta_from_front,
        'Schwerpunkt_Abstand_X_mm': sp_x - platform_center_x,
        'Schwerpunkt_Abstand_Y_mm': sp_y - platform_center_y,
    }
def _interval_union_length(intervals: List[Tuple[float, float]]) -> float:
    clean = sorted((float(a), float(b)) for a, b in intervals if float(b) > float(a))
    if not clean:
        return 0.0
    total = 0.0
    cur_a, cur_b = clean[0]
    for a, b in clean[1:]:
        if a <= cur_b:
            cur_b = max(cur_b, b)
        else:
            total += cur_b - cur_a
            cur_a, cur_b = a, b
    total += cur_b - cur_a
    return total


def _support_width_ratio_for_candidate(state: Dict[str, Any], x: float, y: float, z: float, length: float, width: float) -> float:
    """Ermittelt die gestützte Breite direkt unter einer geplanten Einheit.

    Historische Hilfsfunktion aus V89. Für V112 bleibt sie als Rückfall erhalten;
    die aktive Verladeprüfung nutzt zusätzlich die echte Auflagefläche.
    """
    base_z = float(state.get('base_wood_height', 0.0))
    if float(z) <= base_z + 0.1:
        return 1.0

    rows = _support_surface_rows(state)
    if not rows or float(width) <= 0:
        return 0.0

    # Nur direkte/oberste Auflage unterhalb der neuen Einheit verwenden.
    tops: List[float] = []
    for r in rows:
        rz = safe_number(r.get('Z_mm'), 0.0)
        rh = safe_number(r.get('Höhe_mm'), 0.0)
        top = rz + rh
        if top <= float(z) + 1.0:
            tops.append(top)
    if not tops:
        return 0.0
    top_z = max(tops)

    intervals: List[Tuple[float, float]] = []
    x0, x1 = float(x), float(x) + float(length)
    y0, y1 = float(y), float(y) + float(width)
    for r in rows:
        rz = safe_number(r.get('Z_mm'), 0.0)
        rh = safe_number(r.get('Höhe_mm'), 0.0)
        if abs((rz + rh) - top_z) > 2.0:
            continue
        rx0 = safe_number(r.get('X_mm'), 0.0)
        rx1 = rx0 + safe_number(r.get('Länge_mm'), 0.0)
        # X muss zumindest sinnvoll überlappen, sonst trägt die Reihe nicht.
        x_overlap = max(0.0, min(x1, rx1) - max(x0, rx0))
        if x_overlap <= max(50.0, float(length) * 0.20):
            continue
        ry0 = safe_number(r.get('Y_mm'), 0.0)
        ry1 = ry0 + safe_number(r.get('Breite_mm'), 0.0)
        ya = max(y0, ry0)
        yb = min(y1, ry1)
        if yb > ya:
            intervals.append((ya, yb))

    supported_width = _interval_union_length(intervals)
    return max(0.0, min(1.0, supported_width / max(1.0, float(width))))


def _rect_union_area(rects: List[Tuple[float, float, float, float]]) -> float:
    """Berechnet die Vereinigungsfläche von Rechtecken (x0, x1, y0, y1)."""
    clean: List[Tuple[float, float, float, float]] = []
    for x0, x1, y0, y1 in rects:
        x0, x1, y0, y1 = float(x0), float(x1), float(y0), float(y1)
        if x1 > x0 and y1 > y0:
            clean.append((x0, x1, y0, y1))
    if not clean:
        return 0.0

    xs = sorted(set([r[0] for r in clean] + [r[1] for r in clean]))
    area = 0.0
    for a, b in zip(xs, xs[1:]):
        if b <= a:
            continue
        y_intervals: List[Tuple[float, float]] = []
        for x0, x1, y0, y1 in clean:
            if x0 < b and x1 > a:
                y_intervals.append((y0, y1))
        area += (b - a) * _interval_union_length(y_intervals)
    return area


def _support_area_ratio_for_candidate(state: Dict[str, Any], x: float, y: float, z: float, length: float, width: float) -> float:
    """Ermittelt die gestützte Auflagefläche direkt unter einer geplanten Einheit.

    V112: Diese Prüfung gilt für obere Bauteile UND Bunde. Bewertet wird die
    oberste reale Auflageebene unter der Einheit. Einlagenhöhen dürfen dazwischen
    liegen; entscheidend ist, welche Fläche direkt darunter trägt.

    V118: Die erste Lage zählt nicht mehr automatisch als 100 % getragen.
    Kantholz/Pritsche tragen unten nur über die physische Pritschenlänge, nicht
    im freien Überhang vorne/hinten.
    """
    length = float(length)
    width = float(width)
    footprint = max(1.0, length * width)
    base_z = float(state.get('base_wood_height', 0.0))
    if float(z) <= base_z + 0.1:
        px0 = float(state.get('Überhang_hinten_mm', 0.0) or 0.0)
        px1 = px0 + float(state.get('Länge_mm', 0.0) or 0.0)
        py0 = 0.0
        py1 = float(state.get('Breite_mm', 0.0) or 0.0)
        ox0 = max(float(x), px0)
        ox1 = min(float(x) + length, px1)
        oy0 = max(float(y), py0)
        oy1 = min(float(y) + width, py1)
        supported = max(0.0, ox1 - ox0) * max(0.0, oy1 - oy0)
        return max(0.0, min(1.0, supported / footprint))

    rows = _support_surface_rows(state)
    if not rows or length <= 0 or width <= 0:
        return 0.0

    # Oberste reale Traglage unterhalb der neuen Einheit suchen.
    tops: List[float] = []
    for r in rows:
        rz = safe_number(r.get('Z_mm'), 0.0)
        rh = safe_number(r.get('Höhe_mm'), 0.0)
        top = rz + rh
        if top <= float(z) + 1.0:
            tops.append(top)
    if not tops:
        return 0.0
    top_z = max(tops)

    x0, x1 = float(x), float(x) + length
    y0, y1 = float(y), float(y) + width
    overlaps: List[Tuple[float, float, float, float]] = []
    for r in rows:
        rz = safe_number(r.get('Z_mm'), 0.0)
        rh = safe_number(r.get('Höhe_mm'), 0.0)
        if abs((rz + rh) - top_z) > 2.0:
            continue
        rx0 = safe_number(r.get('X_mm'), 0.0)
        rx1 = rx0 + safe_number(r.get('Länge_mm'), 0.0)
        ry0 = safe_number(r.get('Y_mm'), 0.0)
        ry1 = ry0 + safe_number(r.get('Breite_mm'), 0.0)
        ox0, ox1 = max(x0, rx0), min(x1, rx1)
        oy0, oy1 = max(y0, ry0), min(y1, ry1)
        if ox1 > ox0 and oy1 > oy0:
            overlaps.append((ox0, ox1, oy0, oy1))

    supported_area = _rect_union_area(overlaps)
    return max(0.0, min(1.0, supported_area / footprint))


def _support_surface_rows(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Gibt reale Bauteile und bereits geplante Auflager als Tragflächen zurück."""
    helper_types = {'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    rows: List[Dict[str, Any]] = []
    for row in state.get('placements', []) or []:
        typ = str(row.get('Typ', '') or '').strip()
        if typ not in helper_types and typ != 'Unterbau':
            rows.append(row)
        elif typ == 'Unterbau':
            rows.append(row)
    return rows


def _support_target_ratio(state: Dict[str, Any]) -> float:
    """Gemeinsamer Zielwert für die tragende Auflage bei der Planung."""
    minimum = max(0.0, min(1.0, float(state.get('min_support_width_ratio', 0.35))))
    mode = str(state.get('support_planning_mode', '') or '').strip().lower()
    if 'sicher' in mode:
        return max(minimum, 0.50)
    return minimum


def _support_direct_overlap_rects(
    state: Dict[str, Any],
    x: float,
    y: float,
    z: float,
    length: float,
    width: float,
) -> List[Tuple[float, float, float, float]]:
    """Ermittelt die Rechtecke der obersten direkten Tragfläche."""
    base_z = float(state.get('base_wood_height', 0.0))
    if float(z) <= base_z + 0.1:
        px0 = float(state.get('Überhang_hinten_mm', 0.0) or 0.0)
        px1 = px0 + float(state.get('Länge_mm', 0.0) or 0.0)
        py0, py1 = 0.0, float(state.get('Breite_mm', 0.0) or 0.0)
        ox0, ox1 = max(float(x), px0), min(float(x) + float(length), px1)
        oy0, oy1 = max(float(y), py0), min(float(y) + float(width), py1)
        return [(ox0, ox1, oy0, oy1)] if ox1 > ox0 and oy1 > oy0 else []

    rows = _support_surface_rows(state)
    tops: List[float] = []
    for row in rows:
        rz = safe_number(row.get('Z_mm'), 0.0)
        rh = safe_number(row.get('Höhe_mm'), 0.0)
        top = rz + rh
        if top <= float(z) + 1.0:
            tops.append(top)
    if not tops:
        return []
    top_z = float(z) if state.get('exact_support_contact', False) else max(tops)
    x0, x1 = float(x), float(x) + float(length)
    y0, y1 = float(y), float(y) + float(width)
    overlaps: List[Tuple[float, float, float, float]] = []
    for row in rows:
        rz = safe_number(row.get('Z_mm'), 0.0)
        rh = safe_number(row.get('Höhe_mm'), 0.0)
        if abs((rz + rh) - top_z) > 2.0:
            continue
        rx0 = safe_number(row.get('X_mm'), 0.0)
        rx1 = rx0 + safe_number(row.get('Länge_mm'), 0.0)
        ry0 = safe_number(row.get('Y_mm'), 0.0)
        ry1 = ry0 + safe_number(row.get('Breite_mm'), 0.0)
        ox0, ox1 = max(x0, rx0), min(x1, rx1)
        oy0, oy1 = max(y0, ry0), min(y1, ry1)
        if ox1 > ox0 and oy1 > oy0:
            overlaps.append((ox0, ox1, oy0, oy1))
    return overlaps


def _planned_support_rows_for_candidate(
    state: Dict[str, Any],
    unit: pd.Series,
    x: float,
    y: float,
    z: float,
    length: float,
    width: float,
) -> Optional[List[Dict[str, Any]]]:
    """Plant bei Bedarf verankerte Auflager unter einer Kandidatenfläche.

    Die Auflager stehen bewusst von der Pritsche/Kantholz-Oberkante bis zur
    Unterkante der neuen Einheit. Bereiche, in denen bereits ein unteres
    Bauteil steht, werden nicht überbrückt; dort ist nur die direkte Tragfläche
    zulässig. So können Auflager vor/nach unteren Elementen entstehen, aber
    niemals frei in der Luft. Die zusätzliche lagenweise Breitensuche darf
    seitliche Ausgleichshölzer auf der Pritsche oder auf unteren Tragflächen
    ergänzen; auch diese werden als reale Unterbau-Geometrie gespeichert.
    """
    if not bool(state.get('consider_generated_supports', False)):
        return None
    base_z = float(state.get('base_wood_height', 0.0))
    if float(z) <= base_z + 0.1 or length <= 0 or width <= 0:
        return []

    target_ratio = _support_target_ratio(state)
    footprint = max(1.0, float(length) * float(width))
    direct_rects = _support_direct_overlap_rects(state, x, y, z, length, width)
    current_area = _rect_union_area(direct_rects)
    target_area = target_ratio * footprint
    if current_area + 1e-6 >= target_area:
        return []

    if float(state.get('height_compensation_mm', 0.0)) > .1:
        # Shared shelves need actual, uniformly thin packing material. Do not
        # invent a tall pillar where a normal height-compensation strip cannot fit.
        return transverse_support_rows(
            state, unit, float(x), float(y), float(z), float(length), float(width),
            target_area, direct_rects, _rect_union_area, _row_box_values,
        )

    # Ein verankertes Auflager darf nur auf der physischen Pritsche/Kantholz
    # stehen, nicht im vorderen oder hinteren Überhang.
    deck_x0 = float(state.get('Überhang_hinten_mm', 0.0) or 0.0)
    deck_x1 = deck_x0 + float(state.get('Länge_mm', 0.0) or 0.0)
    platform_width = float(state.get('Breite_mm', 0.0) or 0.0)
    if y < -0.001 or y + width > platform_width + 0.001:
        return None

    rows = _support_surface_rows(state)
    boundaries = {float(x), float(x) + float(length), deck_x0, deck_x1}
    for row in rows:
        rx0 = safe_number(row.get('X_mm'), 0.0)
        rx1 = rx0 + safe_number(row.get('Länge_mm'), 0.0)
        if rx1 > x and rx0 < x + length:
            boundaries.update([rx0, rx1])
    xs = sorted(v for v in boundaries if x - 0.001 <= v <= x + length + 0.001)
    candidates: List[Tuple[float, float, float]] = []
    for a, b in zip(xs, xs[1:]):
        left, right = max(float(x), a), min(float(x) + float(length), b, deck_x1)
        if right - left <= 1.0 or right <= deck_x0:
            continue
        support_box = (left, right, float(y), float(y) + float(width), base_z, float(z))
        blocked = False
        for row in rows:
            box = _row_box_values(row)
            if box is not None and _boxes_overlap_3d(support_box, box, tol=1.0):
                blocked = True
                break
        if not blocked:
            edge_distance = min(left - float(x), float(x) + float(length) - right)
            candidates.append((left, right, edge_distance))

    # Zuerst an den Enden des oberen Elements Auflager vor/nach dem Element
    # nutzen; nur wenn dort kein Platz ist, werden innere freie Segmente genutzt.
    candidates.sort(key=lambda item: (item[2], -(item[1] - item[0])))
    planned: List[Dict[str, Any]] = []
    covered_rects = list(direct_rects)
    remaining_area = max(0.0, target_area - current_area)
    for left, right, _distance in candidates:
        if remaining_area <= 1e-6:
            break
        available_length = right - left
        take_length = min(available_length, remaining_area / max(1.0, float(width)))
        if take_length < 20.0:
            continue
        if left - float(x) <= float(x) + float(length) - right:
            support_x = left
        else:
            support_x = right - take_length
        support_rect = (support_x, support_x + take_length, float(y), float(y) + float(width))
        covered_rects.append(support_rect)
        new_area = _rect_union_area(covered_rects)
        if new_area <= current_area + 1e-6:
            continue
        support_height = float(z) - base_z
        uid = str(unit.get('Einheit_ID', 'Einheit') or 'Einheit')
        row = {key: '' for key in [
            'Fuhre_Nr', 'Fuhrenoption', 'Pritschenname', 'Pritsche', 'Einheit_ID',
            'Typ', 'Anzahl_Bauteile', 'Bauteile', 'Bauteile_Liste', 'Ansicht_Attribut',
            'Ansicht_Label', 'Ansicht_Liste', 'Bund_Attribute', 'Einzellängen_mm',
            'Einzelbreiten_mm', 'Einzelhöhen_mm', 'Einlage_allgemein_mm',
            'Bundeinlage_mm', 'X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm',
            'Höhe_mm', 'Drehung', 'Ebene', 'Gewicht_kg'
        ]}
        row.update({
            'Fuhre_Nr': state.get('Fuhre_Nr'),
            'Fuhrenoption': state.get('Fuhrenoption', ''),
            'Pritschenname': state.get('Pritschenname', ''),
            'Pritsche': state.get('Pritsche', ''),
            'Einheit_ID': f'UBP_{uid}_{len(planned) + 1}',
            'Typ': 'Unterbau',
            'Anzahl_Bauteile': 0,
            'Bauteile': 'X',
            'Bauteile_Liste': 'X',
            'Ansicht_Label': 'X',
            'Ansicht_Liste': 'X',
            'X_mm': round(support_x, 1),
            'Y_mm': round(float(y), 1),
            'Z_mm': round(base_z, 1),
            'Länge_mm': round(take_length, 1),
            'Breite_mm': round(float(width), 1),
            'Höhe_mm': round(support_height, 1),
            'Drehung': 0,
            'Ebene': 'Auflager bei Verladeplanung',
            'Gewicht_kg': 0.0,
            'Auflager_fuer': uid,
            'Auflager_Offset_X_mm': round(support_x - float(x), 1),
            'Auflager_Offset_Y_mm': round(float(y) - float(y), 1),
        })
        planned.append(row)
        current_area = new_area
        remaining_area = max(0.0, target_area - current_area)

    if current_area + 1e-6 < target_area:
        if bool(state.get('allow_transverse_supports', False)):
            # Separate fallback: include already planned supports as obstacles.
            # Never weaken the existing area/length or physical collision checks.
            extra_state = dict(state, placements=list(state.get('placements', [])) + planned)
            extra = transverse_support_rows(
                extra_state, unit, float(x), float(y), float(z), float(length), float(width),
                target_area, covered_rects, _rect_union_area, _row_box_values,
            )
            if extra is not None:
                return planned + extra
        return None
    return planned


def _sync_planned_support_rows_to_load(placements_df: pd.DataFrame) -> pd.DataFrame:
    """Hält berechnete Auflager nach einer Schwerpunkt-/Zentrierkorrektur fest."""
    if placements_df is None or placements_df.empty or 'Typ' not in placements_df.columns:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()
    result = placements_df.copy()
    if 'Auflager_fuer' not in result.columns:
        return result
    real_by_id = {
        str(row.get('Einheit_ID', '')): idx
        for idx, row in result.iterrows()
        if str(row.get('Typ', '')).strip() != 'Unterbau'
    }
    for idx, row in result[result['Typ'].astype(str).eq('Unterbau')].iterrows():
        parent_idx = real_by_id.get(str(row.get('Auflager_fuer', '') or ''))
        if parent_idx is None:
            continue
        parent = result.loc[parent_idx]
        offset_x = safe_number(row.get('Auflager_Offset_X_mm'), 0.0)
        offset_y = safe_number(row.get('Auflager_Offset_Y_mm'), 0.0)
        result.loc[idx, 'X_mm'] = round(safe_number(parent.get('X_mm'), 0.0) + offset_x, 1)
        result.loc[idx, 'Y_mm'] = round(safe_number(parent.get('Y_mm'), 0.0) + offset_y, 1)
    return result


def _edge_free_span_mm(total0: float, total1: float, intervals: List[Tuple[float, float]]) -> float:
    """Grösster freier Randüberhang vor/nach den tragenden Intervallen."""
    total0 = float(total0)
    total1 = float(total1)
    clean = sorted((max(total0, float(a)), min(total1, float(b))) for a, b in intervals if float(b) > float(a))
    clean = [(a, b) for a, b in clean if b > a]
    if not clean:
        return max(0.0, total1 - total0)
    supported_start = min(a for a, _b in clean)
    supported_end = max(b for _a, b in clean)
    return max(0.0, supported_start - total0, total1 - supported_end)


def _support_metrics_for_candidate(state: Dict[str, Any], x: float, y: float, z: float, length: float, width: float) -> Dict[str, float]:
    """V116: Auflagefläche plus freier Überhang in Länge und Breite (nur selektiv genutzt).

    - area_ratio: gestützte Fläche / Grundfläche
    - free_length_mm: grösster freier Randüberhang vorne/hinten
    - free_side_mm: grösster freier Randüberhang links/rechts
    """
    length = float(length)
    width = float(width)
    footprint = max(1.0, length * width)
    base_z = float(state.get('base_wood_height', 0.0))
    if float(z) <= base_z + 0.1:
        # V118: Erste Lage wird gegen die physische Pritsche bewertet.
        # Der Kantholz-/Pritschenauflagerbereich endet an der Pritsche und
        # darf im Überhang vorne/hinten nicht als Auflage zählen.
        x0, x1 = float(x), float(x) + length
        y0, y1 = float(y), float(y) + width
        px0 = float(state.get('Überhang_hinten_mm', 0.0) or 0.0)
        px1 = px0 + float(state.get('Länge_mm', 0.0) or 0.0)
        py0 = 0.0
        py1 = float(state.get('Breite_mm', 0.0) or 0.0)
        ox0, ox1 = max(x0, px0), min(x1, px1)
        oy0, oy1 = max(y0, py0), min(y1, py1)
        supported_area = max(0.0, ox1 - ox0) * max(0.0, oy1 - oy0)
        x_intervals = [(ox0, ox1)] if ox1 > ox0 and oy1 > oy0 else []
        y_intervals = [(oy0, oy1)] if ox1 > ox0 and oy1 > oy0 else []
        return {
            'area_ratio': max(0.0, min(1.0, supported_area / footprint)),
            'free_length_mm': _edge_free_span_mm(x0, x1, x_intervals),
            'free_side_mm': _edge_free_span_mm(y0, y1, y_intervals),
        }

    rows = _support_surface_rows(state)
    if not rows or length <= 0 or width <= 0:
        return {'area_ratio': 0.0, 'free_length_mm': max(0.0, length), 'free_side_mm': max(0.0, width)}

    tops: List[float] = []
    for r in rows:
        rz = safe_number(r.get('Z_mm'), 0.0)
        rh = safe_number(r.get('Höhe_mm'), 0.0)
        top = rz + rh
        if top <= float(z) + 1.0:
            tops.append(top)
    if not tops:
        return {'area_ratio': 0.0, 'free_length_mm': max(0.0, length), 'free_side_mm': max(0.0, width)}
    top_z = max(tops)

    x0, x1 = float(x), float(x) + length
    y0, y1 = float(y), float(y) + width
    overlaps: List[Tuple[float, float, float, float]] = []
    x_intervals: List[Tuple[float, float]] = []
    y_intervals: List[Tuple[float, float]] = []
    for r in rows:
        rz = safe_number(r.get('Z_mm'), 0.0)
        rh = safe_number(r.get('Höhe_mm'), 0.0)
        if abs((rz + rh) - top_z) > 2.0:
            continue
        rx0 = safe_number(r.get('X_mm'), 0.0)
        rx1 = rx0 + safe_number(r.get('Länge_mm'), 0.0)
        ry0 = safe_number(r.get('Y_mm'), 0.0)
        ry1 = ry0 + safe_number(r.get('Breite_mm'), 0.0)
        ox0, ox1 = max(x0, rx0), min(x1, rx1)
        oy0, oy1 = max(y0, ry0), min(y1, ry1)
        if ox1 > ox0 and oy1 > oy0:
            overlaps.append((ox0, ox1, oy0, oy1))
            x_intervals.append((ox0, ox1))
            y_intervals.append((oy0, oy1))

    supported_area = _rect_union_area(overlaps)
    return {
        'area_ratio': max(0.0, min(1.0, supported_area / footprint)),
        'free_length_mm': _edge_free_span_mm(x0, x1, x_intervals),
        'free_side_mm': _edge_free_span_mm(y0, y1, y_intervals),
    }


def can_place_stable(state: Dict[str, Any], unit: pd.Series, x: float, y: float, z: float, length: float, width: float, height: float, weight: float) -> bool:
    if not can_place(state, x, y, z, length, width, height, weight):
        return False
    consider_supports = bool(state.get('consider_generated_supports', False))
    enforce_support = bool(state.get('prevent_wide_on_narrow', True)) or consider_supports
    if not enforce_support:
        return True

    # V116: Auflage kann selektiv nicht nur als Prozentfläche bewertet werden. Optional
    # werden zusätzlich freie Überhänge in Länge und Breite begrenzt.
    max_free_length = max(0.0, float(state.get('max_unsupported_length_mm', 0.0) or 0.0))
    max_free_side = max(0.0, float(state.get('max_unsupported_side_mm', 0.0) or 0.0))
    max_free_length_percent = max(0.0, float(state.get('max_unsupported_length_percent', 0.0) or 0.0))
    max_free_side_percent = max(0.0, float(state.get('max_unsupported_side_percent', 0.0) or 0.0))
    if max_free_length_percent > 0:
        percent_limit = max(0.0, float(length) * max_free_length_percent / 100.0)
        max_free_length = min(max_free_length, percent_limit) if max_free_length > 0 else percent_limit
    if max_free_side_percent > 0:
        percent_limit = max(0.0, float(width) * max_free_side_percent / 100.0)
        max_free_side = min(max_free_side, percent_limit) if max_free_side > 0 else percent_limit
    metrics = _support_metrics_for_candidate(state, x, y, z, length, width)
    min_ratio = _support_target_ratio(state) if consider_supports else max(0.0, min(1.0, float(state.get('min_support_width_ratio', 0.80))))
    if metrics.get('area_ratio', 0.0) + 1e-6 < min_ratio:
        if not consider_supports:
            return False
        planned_supports = _planned_support_rows_for_candidate(state, unit, x, y, z, length, width)
        if planned_supports is None:
            return False
        support_rects = [
            (safe_number(row.get('X_mm')), safe_number(row.get('X_mm')) + safe_number(row.get('Länge_mm')),
             safe_number(row.get('Y_mm')), safe_number(row.get('Y_mm')) + safe_number(row.get('Breite_mm')))
            for row in planned_supports
        ]
        direct_rects = _support_direct_overlap_rects(state, x, y, z, length, width)
        if _rect_union_area(direct_rects + support_rects) + 1e-6 < min_ratio * max(1.0, float(length) * float(width)):
            return False
    if max_free_length > 0 and metrics.get('free_length_mm', 0.0) > max_free_length + 1e-6:
        return False
    if max_free_side > 0 and metrics.get('free_side_mm', 0.0) > max_free_side + 1e-6:
        return False
    return True


def commit_place(
    state: Dict[str, Any],
    unit: pd.Series,
    x: float,
    y: float,
    z: float,
    length: float,
    width: float,
    height: float,
    rotation: int,
    mode: str,
) -> Dict[str, Any]:
    planned_supports = _planned_support_rows_for_candidate(
        state, unit, x, y, z, length, width
    )
    if planned_supports:
        state['placements'].extend(planned_supports)

    placement = {
        'Fuhre_Nr': state['Fuhre_Nr'],
        'Fuhrenoption': state['Fuhrenoption'],
        'Pritschenname': state['Pritschenname'],
        'Pritsche': state['Pritsche'],
        'Einheit_ID': unit['Einheit_ID'],
        'Typ': unit['Typ'],
        'Anzahl_Bauteile': int(unit['Anzahl_Bauteile']),
        'Bauteile': unit['Bauteile'],
        'Bauteile_Liste': unit.get('Bauteile_Liste', unit.get('Bauteile', '')),
        'Ansicht_Attribut': unit.get('Ansicht_Attribut', ''),
        'Ansicht_Label': unit.get('Ansicht_Label', unit.get('Einheit_ID', '')),
        'Ansicht_Liste': unit.get('Ansicht_Liste', unit.get('Ansicht_Label', '')),
        'Bund_Attribute': unit.get('Bund_Attribute', ''),
        'Einzellängen_mm': unit.get('Einzellängen_mm', ''),
        'Einzelbreiten_mm': unit.get('Einzelbreiten_mm', ''),
        'Einzelhöhen_mm': unit.get('Einzelhöhen_mm', ''),
        'Einlage_allgemein_mm': safe_number(unit.get('Einlage_allgemein_mm'), 0.0),
        'Bundeinlage_mm': safe_number(unit.get('Bundeinlage_mm'), 0.0),
        'Logische_Reihenfolge_im_Block': unit.get('Logische_Reihenfolge_im_Block'),
        'X_mm': round(x, 1),
        'Y_mm': round(y, 1),
        'Z_mm': round(z, 1),
        'Länge_mm': round(length, 1),
        'Breite_mm': round(width, 1),
        'Höhe_mm': round(height, 1),
        'Drehung': rotation,
        'Ebene': mode,
        'Gewicht_kg': round(float(unit['Gewicht_kg']), 2),
    }
    state['placements'].append(placement)

    state['current_x'] = x + length + state['gap_length']
    state['current_y'] = y
    state['row_max_width'] = max(state['row_max_width'], width)
    state['layer_max_height'] = max(state['layer_max_height'], height)
    state['used_length'] = max(state['used_length'], x + length)
    state['used_width'] = max(state['used_width'], y + width)
    state['used_height'] = max(state['used_height'], z + height)
    state['total_weight'] += float(unit['Gewicht_kg'])
    state['current_layer_has_bundle'] = bool(state.get('current_layer_has_bundle', False) or str(unit.get('Typ', '')).strip() == 'Bund')
    return placement


def _unit_orientations_for_state(state: Dict[str, Any], unit: pd.Series, allow_rotation: bool) -> List[Tuple[float, float, float, int]]:
    """Mögliche Drehungen einer Verladeeinheit.

    90° bedeutet hier hochkant: Länge bleibt gleich, Breite und Höhe werden getauscht.
    Beispiel: 240 mm breit / 120 mm hoch -> 120 mm breit / 240 mm hoch.
    """
    length = float(unit['Länge_mm'])
    width = float(unit['Breite_mm'])
    height = float(unit['Höhe_mm'])
    rotation_allowed = bool(allow_rotation and state.get('allow_rotation_platform', False))
    orientations = [(length, width, height, 0)]
    if rotation_allowed and abs(width - height) > 0.001:
        orientations.append((length, height, width, 90))
    return orientations


def _current_gap_fit(state: Dict[str, Any], unit: pd.Series, allow_rotation: bool) -> Optional[Tuple[float, float, float, float, float, float, int, str]]:
    """Prüft nur die aktuelle offene Stelle in der aktuellen Reihe/Lage.

    Diese Funktion bewegt nicht in eine neue Reihe oder neue Lage. Sie wird genutzt,
    um kleinere spätere Bunde/Bauteile in vorhandene Löcher zu setzen, bevor ein
    Unterbau erzeugt wird.
    """
    height = float(unit['Höhe_mm'])
    weight = float(unit['Gewicht_kg'])
    x = float(state['current_x'])
    y = float(state['current_y'])
    z = float(state['current_z'])
    for use_length, use_width, use_height, rotation in _unit_orientations_for_state(state, unit, allow_rotation):
        if can_place_stable(state, unit, x, y, z, use_length, use_width, use_height, weight):
            return (x, y, z, use_length, use_width, use_height, rotation, 'Lücke gefüllt')
    return None


def _gap_candidate_score(state: Dict[str, Any], fit: Tuple[float, float, float, float, float, float, int, str]) -> float:
    """Bewertet, wie gut ein Kandidat die offene Stelle füllt."""
    _, _, _, length, width, height, _, _ = fit
    rest_l = max(1.0, float(state['Eff_Länge_mm']) - float(state['current_x']))
    rest_w = max(1.0, float(state['Breite_mm']) - float(state['current_y']))
    fill_l = min(1.0, length / rest_l)
    fill_w = min(1.0, width / rest_w)
    area = length * width
    return fill_l * 1000000.0 + fill_w * 10000.0 + area / 1000.0 + height


def _state_sp_abs_delta_x(
    state: Dict[str, Any],
    extra_x: Optional[float] = None,
    extra_length: float = 0.0,
    extra_width: float = 0.0,
    extra_height: float = 0.0,
    extra_weight: float = 0.0,
    extra_typ: str = '',
) -> float:
    """V124: Schwerpunkt-Abstand einer laufenden Fuhre zur echten Pritschenmitte.

    Wird in der Haupt-Verladelogik als Bewertungswert genutzt, nicht erst im
    PDF. X läuft intern von hinten nach vorne; die Zielmitte ist die Mitte der
    physischen Pritsche: Überhang hinten + Pritschenlänge / 2.
    """
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    total_w = 0.0
    weighted_x = 0.0

    for r in state.get('placements', []) or []:
        typ = str(r.get('Typ', '')).strip()
        if typ in helper_types:
            continue
        length = safe_number(r.get('Länge_mm'), 0.0)
        if length <= 0:
            continue
        w = safe_number(r.get('Gewicht_kg'), 0.0)
        if w <= 0:
            w = max(0.0, length * safe_number(r.get('Breite_mm'), 0.0) * safe_number(r.get('Höhe_mm'), 0.0) / 1_000_000.0)
        if w <= 0:
            continue
        cx = safe_number(r.get('X_mm'), 0.0) + length / 2.0
        total_w += w
        weighted_x += cx * w

    if extra_x is not None and str(extra_typ or '').strip() not in helper_types:
        length = safe_number(extra_length, 0.0)
        if length > 0:
            w = safe_number(extra_weight, 0.0)
            if w <= 0:
                w = max(0.0, length * safe_number(extra_width, 0.0) * safe_number(extra_height, 0.0) / 1_000_000.0)
            if w > 0:
                total_w += w
                weighted_x += (safe_number(extra_x, 0.0) + length / 2.0) * w

    if total_w <= 0:
        return 0.0
    sp_x = weighted_x / total_w
    platform_center_x = safe_number(state.get('Überhang_hinten_mm'), 0.0) + safe_number(state.get('Länge_mm'), 0.0) / 2.0
    return abs(sp_x - platform_center_x)


def _state_sp_abs_delta_y(state: Dict[str, Any], extra_y: Optional[float] = None, extra_width: float = 0.0, extra_weight: float = 0.0, extra_height: float = 0.0, extra_length: float = 0.0, extra_typ: str = '') -> float:
    """Bewertet den Quer-Schwerpunkt einer laufenden Fuhre.

    Die Querposition wird genauso früh wie die Längsposition bewertet. Dadurch
    bleibt links/rechts eine echte Alternative; ein festes Wechselmuster ist
    kein Planungsziel.
    """
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    total_w = 0.0
    weighted_y = 0.0
    for r in state.get('placements', []) or []:
        if str(r.get('Typ', '')).strip() in helper_types:
            continue
        width = safe_number(r.get('Breite_mm'), 0.0)
        if width <= 0:
            continue
        weight = safe_number(r.get('Gewicht_kg'), 0.0)
        if weight <= 0:
            weight = max(0.0, safe_number(r.get('Länge_mm'), 0.0) * width * safe_number(r.get('Höhe_mm'), 0.0) / 1_000_000.0)
        if weight <= 0:
            continue
        total_w += weight
        weighted_y += (safe_number(r.get('Y_mm'), 0.0) + width / 2.0) * weight

    if extra_y is not None and str(extra_typ or '').strip() not in helper_types:
        width = safe_number(extra_width, 0.0)
        weight = safe_number(extra_weight, 0.0)
        if weight <= 0:
            weight = max(0.0, safe_number(extra_length, 0.0) * width * safe_number(extra_height, 0.0) / 1_000_000.0)
        if width > 0 and weight > 0:
            total_w += weight
            weighted_y += (safe_number(extra_y, 0.0) + width / 2.0) * weight

    if total_w <= 0:
        return 0.0
    platform_center_y = safe_number(state.get('Breite_mm'), 0.0) / 2.0
    return abs(weighted_y / total_w - platform_center_y)


def _sp_candidate_x_values_for_unit(
    state: Dict[str, Any],
    base_x: float,
    length: float,
    y: Optional[float] = None,
    width: Optional[float] = None,
    z: Optional[float] = None,
) -> List[float]:
    """V125: X-Kandidaten für dieselbe geplante Platzierung.

    Der Schwerpunkt wird nicht nur am Schluss korrigiert, sondern auch bei
    einzelnen Elementen/Bunden während der Platzierung bewertet. Dafür bekommt
    jede gültige Grundposition zusätzliche X-Varianten. Die spätere Prüfung mit
    can_place_stable entscheidet weiterhin über Auflage, Überhang, Höhe und
    Kollision. So wird kein Teil blind verschoben, aber eine gültige Position,
    welche den Ladungsschwerpunkt näher zur echten Pritschenmitte bringt, kann
    gewählt werden.
    """
    try:
        base_x = float(base_x)
        length = float(length)
    except Exception:
        return [base_x]
    eff_len = float(state.get('Eff_Länge_mm', 0.0) or 0.0)
    if length <= 0 or eff_len <= 0:
        return [base_x]

    min_x = 0.0
    max_x = max(0.0, eff_len - length)
    platform_center_x = safe_number(state.get('Überhang_hinten_mm'), 0.0) + safe_number(state.get('Länge_mm'), 0.0) / 2.0
    centered_x = max(min_x, min(max_x, platform_center_x - length / 2.0))

    values = [base_x, centered_x]
    for step in (50.0, 100.0, 167.0, 250.0, 500.0, 750.0, 1000.0, 1500.0):
        values.append(base_x + step)
        values.append(base_x - step)
        values.append(centered_x + step)
        values.append(centered_x - step)

    # Bei gestapelten Einzelteilen zusätzlich exakt über vorhandenen tragenden
    # Flächen suchen. Die frühere Raster-Suche konnte eine gültige 35-%-Auflage
    # knapp verfehlen und eröffnete dann fälschlich eine neue Pritsche.
    if y is not None and width is not None and z is not None:
        y0, y1 = float(y), float(y) + float(width)
        target_z = float(z)
        for row in _support_surface_rows(state):
            box = _row_box_values(row)
            if box is None:
                continue
            rx0, rx1, ry0, ry1, _rz0, rz1 = box
            if rz1 > target_z + 1.0:
                continue
            if min(y1, ry1) - max(y0, ry0) <= 1.0:
                continue
            values.extend([
                rx0,
                rx1 - length,
                (rx0 + rx1 - length) / 2.0,
            ])

    out: List[float] = []
    seen = set()
    for v in values:
        vv = round(max(min_x, min(max_x, float(v))), 1)
        key = round(vv, 1)
        if key in seen:
            continue
        seen.add(key)
        out.append(vv)
    return out


def _find_later_gap_candidate(pending: List[pd.Series], state: Dict[str, Any], allow_rotation: bool, max_search: int = 40) -> Optional[Tuple[int, Tuple[float, float, float, float, float, float, int, str]]]:
    """Sucht in den nächsten Verladeeinheiten nach einem Teil, das die offene Lücke füllt."""
    if len(pending) <= 1:
        return None
    # Nur suchen, wenn überhaupt schon eine Reihe/Lage begonnen wurde.
    if float(state.get('current_x', 0.0)) <= 0 and float(state.get('current_y', 0.0)) <= 0 and float(state.get('used_height', 0.0)) <= float(state.get('base_wood_height', 0.0)) + 0.1:
        return None
    best: Optional[Tuple[int, Tuple[float, float, float, float, float, float, int, str], float]] = None
    limit = min(len(pending), max_search + 1)
    for idx in range(1, limit):
        fit = _current_gap_fit(state, pending[idx], allow_rotation)
        if fit is None:
            continue
        score = _gap_candidate_score(state, fit)
        if best is None or score > best[2]:
            best = (idx, fit, score)
    if best is None:
        return None
    return best[0], best[1]


def try_place_unit(
    state: Dict[str, Any],
    unit: pd.Series,
    allow_beside: bool,
    allow_stack: bool,
    allow_rotation: bool,
) -> Optional[Dict[str, Any]]:
    height = float(unit['Höhe_mm'])
    weight = float(unit['Gewicht_kg'])

    for use_length, use_width, use_height, rotation in _unit_orientations_for_state(state, unit, allow_rotation):
        # 1. hintereinander in aktueller Reihe
        x = state['current_x']
        y = state['current_y']
        z = state['current_z']
        if can_place_stable(state, unit, x, y, z, use_length, use_width, use_height, weight):
            return commit_place(state, unit, x, y, z, use_length, use_width, use_height, rotation, 'hintereinander')

        # 2. neue Reihe daneben
        if allow_beside and state['row_max_width'] > 0:
            x = 0.0
            y = state['current_y'] + state['row_max_width']
            z = state['current_z']
            if can_place_stable(state, unit, x, y, z, use_length, use_width, use_height, weight):
                state['current_x'] = 0.0
                state['current_y'] = y
                state['row_max_width'] = 0.0
                return commit_place(state, unit, x, y, z, use_length, use_width, use_height, rotation, 'nebeneinander')

        # 3. neue Lage darüber
        if allow_stack and state['layer_max_height'] > 0:
            x = 0.0
            y = 0.0
            # Bundeinlage/Lagenholz nur zwischen separaten Bunden/Lagen verwenden.
            # Innerhalb eines Bundes kommt diese Einlage nicht zum Einsatz.
            # Wenn keine Bundlage betroffen ist, kann optional die allgemeine Einlage
            # zwischen einzelnen Bauteilen/Lagen gerechnet werden.
            current_layer_has_bundle = bool(state.get('current_layer_has_bundle', False))
            next_is_bundle = str(unit.get('Typ', '')).strip() == 'Bund'
            if current_layer_has_bundle or next_is_bundle:
                effective_layer_spacer = float(state.get('layer_spacer_height', 0.0))
            else:
                effective_layer_spacer = float(state.get('general_spacer_height', 0.0))
            z = state['current_z'] + state['layer_max_height'] + max(0.0, effective_layer_spacer)
            if can_place_stable(state, unit, x, y, z, use_length, use_width, use_height, weight):
                state['current_x'] = 0.0
                state['current_y'] = 0.0
                state['current_z'] = z
                state['row_max_width'] = 0.0
                state['layer_max_height'] = 0.0
                state['current_layer_has_bundle'] = False
                return commit_place(state, unit, x, y, z, use_length, use_width, use_height, rotation, 'übereinander')

    return None


def create_loading_plan(
    units: pd.DataFrame,
    platforms: pd.DataFrame,
    base_wood_height: float,
    layer_spacer_height: float,
    gap_length: float,
    allow_beside: bool,
    allow_stack: bool,
    allow_rotation: bool,
    bundle_order_flex_percent: float = 0.0,
    prevent_wide_on_narrow: bool = True,
    min_support_width_ratio: float = 0.80,
    max_unsupported_length_mm: float = 0.0,
    max_unsupported_side_mm: float = 0.0,
    max_unsupported_length_percent: float = 0.0,
    max_unsupported_side_percent: float = 0.0,
    prefer_length_before_stack: bool = False,
    prefer_support_quality: bool = True,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """V17: ruhiger Lagen-Verladevorschlag für eine einzelne Fuhre.

    Diese Version ersetzt die alte Cursor-Logik bewusst:
    - keine aggressive Lochfüllung,
    - keine nachträgliche Z-Spiegelung,
    - keine Einzelteile aus Bund herauslösen,
    - normale 1200er von der Y-Mitte links/rechts,
    - Restbunde nicht automatisch mittig, sondern links/rechts auf Stapel,
    - Pritschen werden fortlaufend und kompakt gefüllt.
    """
    if units.empty or platforms.empty:
        return pd.DataFrame(), pd.DataFrame()

    active_platforms = platforms[platforms['Freigabe'] == True].copy()
    states = [init_platform_state(row, base_wood_height, layer_spacer_height, gap_length) for _, row in active_platforms.iterrows()]
    for state in states:
        state['prevent_wide_on_narrow'] = bool(prevent_wide_on_narrow)
        state['min_support_width_ratio'] = max(0.0, min(1.0, float(min_support_width_ratio)))
        state['max_unsupported_length_mm'] = max(0.0, float(max_unsupported_length_mm or 0.0))
        state['max_unsupported_side_mm'] = max(0.0, float(max_unsupported_side_mm or 0.0))
        state['max_unsupported_length_percent'] = max(0.0, min(100.0, float(max_unsupported_length_percent or 0.0)))
        state['max_unsupported_side_percent'] = max(0.0, min(100.0, float(max_unsupported_side_percent or 0.0)))
        state['prefer_length_before_stack'] = bool(prefer_length_before_stack)
        state['prefer_support_quality'] = bool(prefer_support_quality)
        _clean_init_runtime_state(state)

    not_loaded: List[Dict[str, Any]] = []

    def append_not_loaded(unit: pd.Series) -> None:
        not_loaded.append({
            'Fuhre_Nr': None,
            'Fuhrenoption': '',
            'Pritschenname': '',
            'Pritsche': 'NICHT VERLADEN',
            'Einheit_ID': unit['Einheit_ID'],
            'Typ': unit['Typ'],
            'Anzahl_Bauteile': int(unit['Anzahl_Bauteile']),
            'Bauteile': unit['Bauteile'],
            'Bauteile_Liste': unit.get('Bauteile_Liste', unit.get('Bauteile', '')),
            'Ansicht_Attribut': unit.get('Ansicht_Attribut', ''),
            'Ansicht_Label': unit.get('Ansicht_Label', unit.get('Einheit_ID', '')),
            'Ansicht_Liste': unit.get('Ansicht_Liste', unit.get('Ansicht_Label', '')),
            'Einzellängen_mm': unit.get('Einzellängen_mm', ''),
            'Einzelbreiten_mm': unit.get('Einzelbreiten_mm', ''),
            'Einzelhöhen_mm': unit.get('Einzelhöhen_mm', ''),
            'Einlage_allgemein_mm': safe_number(unit.get('Einlage_allgemein_mm'), 0.0),
            'Bundeinlage_mm': safe_number(unit.get('Bundeinlage_mm'), 0.0),
            'X_mm': None,
            'Y_mm': None,
            'Z_mm': None,
            'Länge_mm': unit['Länge_mm'],
            'Breite_mm': unit['Breite_mm'],
            'Höhe_mm': unit['Höhe_mm'],
            'Drehung': None,
            'Ebene': 'nicht passend',
            'Gewicht_kg': round(float(unit['Gewicht_kg']), 2),
        })

    pending: List[pd.Series] = [row for _, row in units.iterrows()]
    flex_percent = max(0.0, min(100.0, float(bundle_order_flex_percent or 0.0)))
    lookahead_max = 1 if flex_percent <= 0.001 else max(1, int(round(1 + (flex_percent / 100.0) * 20)))
    # Kurze Vorschau: Eine Position wird nicht nur danach bewertet, ob sie
    # jetzt passt, sondern auch danach, ob die nächsten Einheiten noch sinnvoll
    # auf derselben Pritsche/Lage platziert werden können.
    lookahead_units = min(3, max(0, lookahead_max))

    while pending:
        if lookahead_max == 1 and len(states) == 1:
            # Schneller, aber ergebnisgleicher Pfad für die Pritschenblockprüfung:
            # Bei genau einer Pritsche und strikt vorgegebener Reihenfolge gibt es
            # weder eine Einheit noch eine Zielpritsche auszuwählen. Deepcopy,
            # Bewertung und Zukunftssimulation hatten daher keinen Einfluss auf
            # das Ergebnis und verdoppelten nur einen grossen Teil der Arbeit.
            unit = pending.pop(0)
            result = _clean_place_unit(
                states[0],
                unit,
                allow_beside=allow_beside,
                allow_stack=allow_stack,
                allow_rotation=allow_rotation,
            )
            if result is None:
                append_not_loaded(unit)
            continue

        placed = False
        best: Optional[Tuple[float, int, int, Dict[str, Any]]] = None
        best_state: Optional[Dict[str, Any]] = None

        search_count = min(len(pending), lookahead_max)
        for unit_idx in range(search_count):
            unit = pending[unit_idx]
            for state_idx, state in enumerate(states):
                trial_state = copy.deepcopy(state)
                result = _clean_place_unit(
                    trial_state,
                    unit,
                    allow_beside=allow_beside,
                    allow_stack=allow_stack,
                    allow_rotation=allow_rotation,
                )
                if result is None:
                    continue
                future_state = copy.deepcopy(trial_state)
                future_placed = 0
                for future_unit in pending[unit_idx + 1:unit_idx + 1 + lookahead_units]:
                    future_trial = copy.deepcopy(future_state)
                    future_result = _clean_place_unit(
                        future_trial,
                        future_unit,
                        allow_beside=allow_beside,
                        allow_stack=allow_stack,
                        allow_rotation=allow_rotation,
                    )
                    if future_result is None:
                        break
                    future_state = future_trial
                    future_placed += 1
                # Je weniger strikt die Reihenfolge ist, desto kleiner wird die Strafung
                # für vorgezogene Bunde. Die Einheit selbst bleibt immer als Bund erhalten.
                order_penalty = unit_idx * (100.0 - flex_percent) * 10000.0
                z_score = safe_number(result.get('Z_mm'), 0.0) * 1000000.0
                # V126: Roh-X nur noch schwach bewerten. Die frühere starke X-Strafe
                # hat gültige, weiter vorne liegende Schwerpunkt-Positionen wieder benachteiligt.
                x_score = safe_number(result.get('X_mm'), 0.0) * 15.0
                # Bei gleicher Lage breite/lange Bunde eher unten nehmen.
                footprint_bonus = safe_number(result.get('Breite_mm'), 0.0) * 100.0 + safe_number(result.get('Länge_mm'), 0.0) * 0.1
                used_length_score = safe_number(trial_state.get('used_length'), 0.0) * 0.25
                # V126: Schwerpunkt als echtes Entscheidungskriterium, nicht nur Anzeige.
                sp_score = (
                    _state_sp_abs_delta_x(trial_state) * 6500.0
                    + _state_sp_abs_delta_y(trial_state) * 4200.0
                )
                # Ein Kandidat, der die nächsten Einheiten blockiert, wird
                # gegenüber einer gleich niedrigen und tragfähigen Alternative
                # zurückgestellt. Die Vorschau bleibt bewusst kurz.
                future_penalty = (lookahead_units - future_placed) * 180000.0
                future_sp_score = (
                    _state_sp_abs_delta_x(future_state) * 1200.0
                    + _state_sp_abs_delta_y(future_state) * 900.0
                ) if future_placed else 0.0
                score = (
                    order_penalty + z_score + x_score + used_length_score
                    + sp_score + future_penalty + future_sp_score - footprint_bonus
                )
                if best is None or score < best[0]:
                    best = (score, unit_idx, state_idx, result)
                    best_state = trial_state

        if best is not None and best_state is not None:
            _, unit_idx, state_idx, _result = best
            states[state_idx] = best_state
            pending.pop(unit_idx)
            placed = True

        if not placed:
            unit = pending.pop(0)
            append_not_loaded(unit)

    placements: List[Dict[str, Any]] = []
    summary: List[Dict[str, Any]] = []
    for state in states:
        placements.extend(state['placements'])
        summary.append({
            'Fuhre_Nr': state['Fuhre_Nr'],
            'Fuhrenoption': state['Fuhrenoption'],
            'Pritschenname': state['Pritschenname'],
            'Pritsche': state['Pritsche'],
            'Länge genutzt_mm': round(state['used_length'], 1),
            'Breite genutzt_mm': round(state['used_width'], 1),
            'Höhe genutzt_mm': round(state['used_height'], 1),
            'Gewicht genutzt_kg': round(state['total_weight'], 2),
            'Eigengewicht Pritsche_kg': round(state.get('Eigengewicht_Pritsche_kg', 0.0), 2),
            'Gesamtgewicht inkl. Pritsche_kg': round(state['total_weight'] + state.get('Eigengewicht_Pritsche_kg', 0.0), 2),
            'Max Länge effektiv_mm': round(state['Eff_Länge_mm'], 1),
            'Max Breite_mm': round(state['Breite_mm'], 1),
            'Max Höhe_mm': round(state['Max_Höhe_mm'], 1),
            'Max Gewicht_kg': round(state['Max_Gewicht_kg'], 1),
        })

    placements.extend(not_loaded)
    return pd.DataFrame(placements), pd.DataFrame(summary)


# -----------------------------------------------------------------------------
# V17: ruhiger Neuaufbau der Platzierlogik
# -----------------------------------------------------------------------------
def _clean_init_runtime_state(state: Dict[str, Any]) -> None:
    """Initialisiert die einfachen Lagen-/Spurwerte für die ruhige Verladelogik.

    V28: links und rechts bekommen eigene Höhenentwicklung. Damit wird nicht mehr
    künstlich versucht, die ganze Pritsche auf gleicher Lagehöhe zu halten.
    """
    base_z = float(state.get('base_wood_height', 0.0))
    state['_clean_center_y'] = float(state['Breite_mm']) / 2.0
    state['_clean_lane_x'] = {'left': 0.0, 'right': 0.0}
    state['_clean_side_z'] = {'left': base_z, 'right': base_z}
    state['_clean_side_layer_height'] = {'left': 0.0, 'right': 0.0}
    state['_clean_side_layer_has_bundle'] = {'left': False, 'right': False}
    state['_clean_layer_z'] = base_z
    state['_clean_layer_height'] = 0.0
    state['_clean_layer_has_bundle'] = False
    state['_clean_layer_units'] = 0
    state['_clean_side_toggle'] = 'left'


def _clean_effective_spacer_for_side(state: Dict[str, Any], side: str, unit: pd.Series) -> float:
    """Bestimmt die Einlage für einen einzelnen Seitenstapel."""
    side_height = float(state.get('_clean_side_layer_height', {}).get(side, 0.0))
    if side_height <= 0:
        return 0.0
    current_has_bundle = bool(state.get('_clean_side_layer_has_bundle', {}).get(side, False))
    next_is_bundle = str(unit.get('Typ', '')).strip() == 'Bund'
    if current_has_bundle or next_is_bundle:
        return float(state.get('layer_spacer_height', 0.0))
    return float(state.get('general_spacer_height', 0.0))


def _clean_start_new_side_layer(state: Dict[str, Any], side: str, unit: pd.Series, height_mm: Optional[float] = None) -> Optional[Tuple[float, float]]:
    """Startet nur auf einer Seite eine neue Lage.

    Rückgabe: (new_x, new_z) oder None wenn Höhe nicht mehr passt.
    """
    base_z = float(state.get('_clean_side_z', {}).get(side, state.get('base_wood_height', 0.0)))
    base_h = float(state.get('_clean_side_layer_height', {}).get(side, 0.0))
    spacer = _clean_effective_spacer_for_side(state, side, unit)
    check_height = float(unit['Höhe_mm'] if height_mm is None else height_mm)
    new_z = base_z + base_h + max(0.0, spacer)
    if new_z + check_height > float(state['Max_Höhe_mm']):
        return None
    return (0.0, new_z)


def _clean_start_new_common_layer(state: Dict[str, Any], unit: pd.Series, height_mm: Optional[float] = None) -> Optional[Tuple[float, float]]:
    """Startet für breite/mittige Einheiten eine gemeinsame neue Lage über beiden Seiten."""
    left_top = float(state.get('_clean_side_z', {}).get('left', 0.0)) + float(state.get('_clean_side_layer_height', {}).get('left', 0.0))
    right_top = float(state.get('_clean_side_z', {}).get('right', 0.0)) + float(state.get('_clean_side_layer_height', {}).get('right', 0.0))
    next_is_bundle = str(unit.get('Typ', '')).strip() == 'Bund'
    has_bundle = bool(state.get('_clean_side_layer_has_bundle', {}).get('left', False) or state.get('_clean_side_layer_has_bundle', {}).get('right', False) or next_is_bundle)
    spacer = float(state.get('layer_spacer_height' if has_bundle else 'general_spacer_height', 0.0))
    check_height = float(unit['Höhe_mm'] if height_mm is None else height_mm)
    new_z = max(left_top, right_top) + max(0.0, spacer)
    if new_z + check_height > float(state['Max_Höhe_mm']):
        return None
    return (0.0, new_z)


def _clean_sync_global_layer_fields(state: Dict[str, Any]) -> None:
    """Hält alte Summary-Felder mit der neuen Seitenlogik synchron."""
    left_z = float(state.get('_clean_side_z', {}).get('left', 0.0))
    right_z = float(state.get('_clean_side_z', {}).get('right', 0.0))
    left_h = float(state.get('_clean_side_layer_height', {}).get('left', 0.0))
    right_h = float(state.get('_clean_side_layer_height', {}).get('right', 0.0))
    state['_clean_layer_z'] = min(left_z, right_z)
    state['_clean_layer_height'] = max(left_z + left_h, right_z + right_h) - state['_clean_layer_z']
    state['_clean_layer_has_bundle'] = bool(state.get('_clean_side_layer_has_bundle', {}).get('left', False) or state.get('_clean_side_layer_has_bundle', {}).get('right', False))
    state['layer_max_height'] = max(left_h, right_h)
    state['current_layer_has_bundle'] = bool(state['_clean_layer_has_bundle'])


def _clean_y_for_side(platform_width: float, item_width: float, side: str, state: Optional[Dict[str, Any]] = None) -> float:
    center = platform_width / 2.0
    if state is not None and bool(state.get('Runge_aktiv', False)):
        runge_left, runge_right = _runge_zone(state)
        if side == 'left':
            return max(0.0, runge_left - item_width)
        return min(max(runge_right, 0.0), max(0.0, platform_width - item_width))
    if side == 'left':
        return max(0.0, center - item_width)
    return min(center, max(0.0, platform_width - item_width))


def _clean_try_place_on_current_layer(
    state: Dict[str, Any],
    unit: pd.Series,
    allow_beside: bool,
    allow_rotation: bool,
    allow_stack: bool = True,
) -> Optional[Dict[str, Any]]:
    """Platziert eine Einheit mit unabhängigen Höhen links/rechts.

    V126:
    - links und rechts dürfen eigene Lagenhöhen haben
    - breite Einheiten werden als gemeinsame mittige Lage behandelt
    - für jede Grundposition werden echte X-Kandidaten geprüft
    - die Schwerpunktbewertung entscheidet innerhalb gültiger Positionen stärker
      als die alte kompakte/hintenliegende X-Vorgabe.
    """
    height = float(unit['Höhe_mm'])
    weight = float(unit['Gewicht_kg'])
    platform_width = float(state['Breite_mm'])
    center = platform_width / 2.0

    best: Optional[Tuple[float, Dict[str, Any], Tuple[str, ...], float, Dict[str, Any]]] = None

    for use_length, use_width, use_height, rotation in _unit_orientations_for_state(state, unit, allow_rotation):
        if use_width > platform_width + 0.001:
            continue

        wide = bool(use_width >= platform_width * 0.75 or use_width > center + 1.0)
        if wide:
            cur_x = max(float(state['_clean_lane_x']['left']), float(state['_clean_lane_x']['right']))
            cur_z = max(float(state['_clean_side_z']['left']), float(state['_clean_side_z']['right']))
            y = max(0.0, (platform_width - use_width) / 2.0)
            candidates = []
            if can_place_stable(state, unit, cur_x, y, cur_z, use_length, use_width, use_height, weight):
                candidates.append((cur_x, cur_z, False))
            # Runge: breite/mittige Bunde dürfen erst oberhalb der Runge über die Mitte.
            # Dafür gezielt einen Kandidaten auf Runge-Höhe prüfen.
            if bool(state.get('Runge_aktiv', False)) and _crosses_runge_zone(state, y, use_width):
                rz = max(float(state.get('Rungenhoehe_mm', 2500.0)), cur_z)
                if can_place_stable(state, unit, cur_x, y, rz, use_length, use_width, use_height, weight):
                    candidates.append((cur_x, rz, True))
            if allow_stack:
                new_common = _clean_start_new_common_layer(state, unit, use_height)
                if new_common is not None:
                    nx, nz = new_common
                    candidates.append((nx, nz, True))
            if bool(state.get('prefer_length_before_stack', False)) and any(not item[2] for item in candidates):
                candidates = [item for item in candidates if not item[2]]
            for base_x, z, new_layer in candidates:
                for x in _sp_candidate_x_values_for_unit(state, base_x, use_length, y=y, width=use_width, z=z):
                    if not can_place_stable(state, unit, x, y, z, use_length, use_width, use_height, weight):
                        continue
                    # V126: nicht mehr blind kleine X-Werte bevorzugen.
                    # Entscheidend ist: gültig + Schwerpunkt näher zur echten Pritschenmitte.
                    sp_score = (
                        _state_sp_abs_delta_x(state, x, use_length, use_width, use_height, weight, unit.get('Typ', '')) * 6500.0
                        + _state_sp_abs_delta_y(state, y, use_width, weight, use_height, use_length, unit.get('Typ', '')) * 4200.0
                    )
                    support_metrics = _support_metrics_for_candidate(state, x, y, z, use_length, use_width)
                    support_score = 0.0
                    if bool(state.get('prefer_support_quality', True)):
                        support_score = (
                            (1.0 - support_metrics.get('area_ratio', 0.0)) * 8000000.0
                            + support_metrics.get('free_length_mm', 0.0) * 1800.0
                            + support_metrics.get('free_side_mm', 0.0) * 1800.0
                        )
                    compact_score = abs(float(x) - float(base_x)) * 18.0
                    score = z * 1000000.0 + support_score + sp_score + compact_score - use_width
                    candidate = {
                        'x': x, 'y': y, 'z': z, 'length': use_length, 'width': use_width,
                        'height': use_height, 'rotation': rotation, 'mode': 'breit/mittig / SP-X-Kandidaten',
                        'new_layer': new_layer, 'wide': True
                    }
                    updates = {'left': (x + use_length + float(state['gap_length']), z, use_height), 'right': (x + use_length + float(state['gap_length']), z, use_height)}
                    if best is None or score < best[0]:
                        best = (score, candidate, ('left', 'right'), x + use_length + float(state['gap_length']), updates)
            continue

        sides = ['left']
        if allow_beside:
            lx = float(state['_clean_lane_x']['left'])
            rx = float(state['_clean_lane_x']['right'])
            if abs(lx - rx) < 1.0:
                first = str(state.get('_clean_side_toggle', 'left'))
                sides = [first, 'right' if first == 'left' else 'left']
            elif lx < rx:
                sides = ['left', 'right']
            else:
                sides = ['right', 'left']

        for side in sides:
            y = _clean_y_for_side(platform_width, use_width, side, state)
            side_x = float(state['_clean_lane_x'][side])
            side_z = float(state['_clean_side_z'][side])
            candidates = []
            current_layer_x_values = _sp_candidate_x_values_for_unit(
                state, side_x, use_length, y=y, width=use_width, z=side_z
            )
            if any(
                can_place_stable(state, unit, x, y, side_z, use_length, use_width, use_height, weight)
                for x in current_layer_x_values
            ):
                candidates.append((side_x, side_z, False))
            if allow_stack:
                new_side = _clean_start_new_side_layer(state, side, unit, use_height)
                if new_side is not None:
                    nx, nz = new_side
                    candidates.append((nx, nz, True))
            if bool(state.get('prefer_length_before_stack', False)) and any(not item[2] for item in candidates):
                candidates = [item for item in candidates if not item[2]]
            for base_x, z, new_layer in candidates:
                for x in _sp_candidate_x_values_for_unit(state, base_x, use_length, y=y, width=use_width, z=z):
                    if not can_place_stable(state, unit, x, y, z, use_length, use_width, use_height, weight):
                        continue
                    other = 'right' if side == 'left' else 'left'
                    after_x = x + use_length + float(state['gap_length'])
                    balance = abs(after_x - float(state['_clean_lane_x'][other]))
                    # V126: echte Alternativpositionen für kurze Elemente wie BE71.
                    # Schwerpunkt wird stärker gewichtet, Roh-X nicht mehr als hinten/klein bevorzugt.
                    sp_score = (
                        _state_sp_abs_delta_x(state, x, use_length, use_width, use_height, weight, unit.get('Typ', '')) * 6500.0
                        + _state_sp_abs_delta_y(state, y, use_width, weight, use_height, use_length, unit.get('Typ', '')) * 4200.0
                    )
                    support_metrics = _support_metrics_for_candidate(state, x, y, z, use_length, use_width)
                    support_score = 0.0
                    if bool(state.get('prefer_support_quality', True)):
                        support_score = (
                            (1.0 - support_metrics.get('area_ratio', 0.0)) * 8000000.0
                            + support_metrics.get('free_length_mm', 0.0) * 1800.0
                            + support_metrics.get('free_side_mm', 0.0) * 1800.0
                        )
                    compact_score = abs(float(x) - float(base_x)) * 18.0
                    balance_score = balance * 0.35
                    score = z * 1000000.0 + support_score + sp_score + compact_score + balance_score
                    candidate = {
                        'x': x, 'y': y, 'z': z, 'length': use_length, 'width': use_width,
                        'height': use_height, 'rotation': rotation, 'mode': f'{side} / unabhängige Stapelhöhe / SP-X-Kandidaten',
                        'new_layer': new_layer, 'wide': False
                    }
                    updates = {side: (after_x, z, use_height)}
                    if best is None or score < best[0]:
                        best = (score, candidate, (side,), after_x, updates)

    if best is None:
        return None

    _score, cand, affected_sides, new_lane_x, side_updates = best
    state['current_z'] = cand['z']
    placement = commit_place(
        state,
        unit,
        cand['x'], cand['y'], cand['z'],
        cand['length'], cand['width'], cand['height'],
        cand['rotation'], cand['mode'],
    )

    is_bundle = str(unit.get('Typ', '')).strip() == 'Bund'
    for side, (after_x, z, h) in side_updates.items():
        if cand.get('wide') and cand.get('new_layer'):
            state['_clean_lane_x'][side] = after_x
            state['_clean_side_z'][side] = z
            state['_clean_side_layer_height'][side] = h
            state['_clean_side_layer_has_bundle'][side] = is_bundle
        elif cand.get('new_layer'):
            state['_clean_lane_x'][side] = after_x
            state['_clean_side_z'][side] = z
            state['_clean_side_layer_height'][side] = h
            state['_clean_side_layer_has_bundle'][side] = is_bundle
        else:
            state['_clean_lane_x'][side] = max(float(state['_clean_lane_x'][side]), after_x)
            state['_clean_side_layer_height'][side] = max(float(state['_clean_side_layer_height'][side]), h)
            state['_clean_side_layer_has_bundle'][side] = bool(state['_clean_side_layer_has_bundle'][side] or is_bundle)
            # side_z bleibt auf derselben Lage

    state['_clean_layer_units'] = int(state.get('_clean_layer_units', 0)) + 1
    _clean_sync_global_layer_fields(state)
    return placement


def _clean_place_unit(
    state: Dict[str, Any],
    unit: pd.Series,
    allow_beside: bool,
    allow_stack: bool,
    allow_rotation: bool,
) -> Optional[Dict[str, Any]]:
    """Platziert eine Einheit direkt mit der Seiten-/Stapel-Logik.

    Wichtig: Es gibt keine gemeinsame _clean_new_layer-Funktion mehr,
    weil links und rechts unabhängig in der Höhe aufgebaut werden dürfen.
    """
    return _clean_try_place_on_current_layer(
        state,
        unit,
        allow_beside,
        allow_rotation,
        allow_stack=allow_stack,
    )


def create_loading_plan(
    units: pd.DataFrame,
    platforms: pd.DataFrame,
    base_wood_height: float,
    layer_spacer_height: float,
    gap_length: float,
    allow_beside: bool,
    allow_stack: bool,
    allow_rotation: bool,
    bundle_order_flex_percent: float = 0.0,
    prevent_wide_on_narrow: bool = True,
    min_support_width_ratio: float = 0.80,
    max_unsupported_length_mm: float = 0.0,
    max_unsupported_side_mm: float = 0.0,
    max_unsupported_length_percent: float = 0.0,
    max_unsupported_side_percent: float = 0.0,
    prefer_length_before_stack: bool = False,
    prefer_support_quality: bool = True,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """V17: ruhiger Lagen-Verladevorschlag für eine einzelne Fuhre.

    Diese Version ersetzt die alte Cursor-Logik bewusst:
    - keine aggressive Lochfüllung,
    - keine nachträgliche Z-Spiegelung,
    - keine Einzelteile aus Bund herauslösen,
    - normale 1200er von der Y-Mitte links/rechts,
    - Restbunde nicht automatisch mittig, sondern links/rechts auf Stapel,
    - Pritschen werden fortlaufend und kompakt gefüllt.
    """
    if units.empty or platforms.empty:
        return pd.DataFrame(), pd.DataFrame()

    active_platforms = platforms[platforms['Freigabe'] == True].copy()
    states = [init_platform_state(row, base_wood_height, layer_spacer_height, gap_length) for _, row in active_platforms.iterrows()]
    for state in states:
        state['prevent_wide_on_narrow'] = bool(prevent_wide_on_narrow)
        state['min_support_width_ratio'] = max(0.0, min(1.0, float(min_support_width_ratio)))
        state['max_unsupported_length_mm'] = max(0.0, float(max_unsupported_length_mm or 0.0))
        state['max_unsupported_side_mm'] = max(0.0, float(max_unsupported_side_mm or 0.0))
        state['max_unsupported_length_percent'] = max(0.0, min(100.0, float(max_unsupported_length_percent or 0.0)))
        state['max_unsupported_side_percent'] = max(0.0, min(100.0, float(max_unsupported_side_percent or 0.0)))
        state['prefer_length_before_stack'] = bool(prefer_length_before_stack)
        state['prefer_support_quality'] = bool(prefer_support_quality)
        _clean_init_runtime_state(state)

    not_loaded: List[Dict[str, Any]] = []

    def append_not_loaded(unit: pd.Series) -> None:
        not_loaded.append({
            'Fuhre_Nr': None,
            'Fuhrenoption': '',
            'Pritschenname': '',
            'Pritsche': 'NICHT VERLADEN',
            'Einheit_ID': unit['Einheit_ID'],
            'Typ': unit['Typ'],
            'Anzahl_Bauteile': int(unit['Anzahl_Bauteile']),
            'Bauteile': unit['Bauteile'],
            'Bauteile_Liste': unit.get('Bauteile_Liste', unit.get('Bauteile', '')),
            'Ansicht_Attribut': unit.get('Ansicht_Attribut', ''),
            'Ansicht_Label': unit.get('Ansicht_Label', unit.get('Einheit_ID', '')),
            'Ansicht_Liste': unit.get('Ansicht_Liste', unit.get('Ansicht_Label', '')),
            'Einzellängen_mm': unit.get('Einzellängen_mm', ''),
            'Einzelbreiten_mm': unit.get('Einzelbreiten_mm', ''),
            'Einzelhöhen_mm': unit.get('Einzelhöhen_mm', ''),
            'Einlage_allgemein_mm': safe_number(unit.get('Einlage_allgemein_mm'), 0.0),
            'Bundeinlage_mm': safe_number(unit.get('Bundeinlage_mm'), 0.0),
            'X_mm': None,
            'Y_mm': None,
            'Z_mm': None,
            'Länge_mm': unit['Länge_mm'],
            'Breite_mm': unit['Breite_mm'],
            'Höhe_mm': unit['Höhe_mm'],
            'Drehung': None,
            'Ebene': 'nicht passend',
            'Gewicht_kg': round(float(unit['Gewicht_kg']), 2),
        })

    pending: List[pd.Series] = [row for _, row in units.iterrows()]
    flex_percent = max(0.0, min(100.0, float(bundle_order_flex_percent or 0.0)))
    lookahead_max = 1 if flex_percent <= 0.001 else max(1, int(round(1 + (flex_percent / 100.0) * 20)))
    # Kurze Vorschau: Eine Position wird nicht nur danach bewertet, ob sie
    # jetzt passt, sondern auch danach, ob die nächsten Einheiten noch sinnvoll
    # auf derselben Pritsche/Lage platziert werden können.
    lookahead_units = min(3, max(0, lookahead_max))

    while pending:
        if lookahead_max == 1 and len(states) == 1:
            # Schneller, aber ergebnisgleicher Pfad für die Pritschenblockprüfung:
            # Bei genau einer Pritsche und strikt vorgegebener Reihenfolge gibt es
            # weder eine Einheit noch eine Zielpritsche auszuwählen. Deepcopy,
            # Bewertung und Zukunftssimulation hatten daher keinen Einfluss auf
            # das Ergebnis und verdoppelten nur einen grossen Teil der Arbeit.
            unit = pending.pop(0)
            result = _clean_place_unit(
                states[0],
                unit,
                allow_beside=allow_beside,
                allow_stack=allow_stack,
                allow_rotation=allow_rotation,
            )
            if result is None:
                append_not_loaded(unit)
            continue

        placed = False
        best: Optional[Tuple[float, int, int, Dict[str, Any]]] = None
        best_state: Optional[Dict[str, Any]] = None

        search_count = min(len(pending), lookahead_max)
        for unit_idx in range(search_count):
            unit = pending[unit_idx]
            for state_idx, state in enumerate(states):
                trial_state = copy.deepcopy(state)
                result = _clean_place_unit(
                    trial_state,
                    unit,
                    allow_beside=allow_beside,
                    allow_stack=allow_stack,
                    allow_rotation=allow_rotation,
                )
                if result is None:
                    continue
                future_state = copy.deepcopy(trial_state)
                future_placed = 0
                for future_unit in pending[unit_idx + 1:unit_idx + 1 + lookahead_units]:
                    future_trial = copy.deepcopy(future_state)
                    future_result = _clean_place_unit(
                        future_trial,
                        future_unit,
                        allow_beside=allow_beside,
                        allow_stack=allow_stack,
                        allow_rotation=allow_rotation,
                    )
                    if future_result is None:
                        break
                    future_state = future_trial
                    future_placed += 1
                # Je weniger strikt die Reihenfolge ist, desto kleiner wird die Strafung
                # für vorgezogene Bunde. Die Einheit selbst bleibt immer als Bund erhalten.
                order_penalty = unit_idx * (100.0 - flex_percent) * 10000.0
                z_score = safe_number(result.get('Z_mm'), 0.0) * 1000000.0
                # V126: Roh-X nur noch schwach bewerten. Die frühere starke X-Strafe
                # hat gültige, weiter vorne liegende Schwerpunkt-Positionen wieder benachteiligt.
                x_score = safe_number(result.get('X_mm'), 0.0) * 15.0
                # Bei gleicher Lage breite/lange Bunde eher unten nehmen.
                footprint_bonus = safe_number(result.get('Breite_mm'), 0.0) * 100.0 + safe_number(result.get('Länge_mm'), 0.0) * 0.1
                used_length_score = safe_number(trial_state.get('used_length'), 0.0) * 0.25
                # V126: Schwerpunkt als echtes Entscheidungskriterium, nicht nur Anzeige.
                sp_score = (
                    _state_sp_abs_delta_x(trial_state) * 6500.0
                    + _state_sp_abs_delta_y(trial_state) * 4200.0
                )
                # Ein Kandidat, der die nächsten Einheiten blockiert, wird
                # gegenüber einer gleich niedrigen und tragfähigen Alternative
                # zurückgestellt. Die Vorschau bleibt bewusst kurz.
                future_penalty = (lookahead_units - future_placed) * 180000.0
                future_sp_score = (
                    _state_sp_abs_delta_x(future_state) * 1200.0
                    + _state_sp_abs_delta_y(future_state) * 900.0
                ) if future_placed else 0.0
                score = (
                    order_penalty + z_score + x_score + used_length_score
                    + sp_score + future_penalty + future_sp_score - footprint_bonus
                )
                if best is None or score < best[0]:
                    best = (score, unit_idx, state_idx, result)
                    best_state = trial_state

        if best is not None and best_state is not None:
            _, unit_idx, state_idx, _result = best
            states[state_idx] = best_state
            pending.pop(unit_idx)
            placed = True

        if not placed:
            unit = pending.pop(0)
            append_not_loaded(unit)

    placements: List[Dict[str, Any]] = []
    summary: List[Dict[str, Any]] = []
    for state in states:
        placements.extend(state['placements'])
        summary.append({
            'Fuhre_Nr': state['Fuhre_Nr'],
            'Fuhrenoption': state['Fuhrenoption'],
            'Pritschenname': state['Pritschenname'],
            'Pritsche': state['Pritsche'],
            'Länge genutzt_mm': round(state['used_length'], 1),
            'Breite genutzt_mm': round(state['used_width'], 1),
            'Höhe genutzt_mm': round(state['used_height'], 1),
            'Gewicht genutzt_kg': round(state['total_weight'], 2),
            'Eigengewicht Pritsche_kg': round(state.get('Eigengewicht_Pritsche_kg', 0.0), 2),
            'Gesamtgewicht inkl. Pritsche_kg': round(state['total_weight'] + state.get('Eigengewicht_Pritsche_kg', 0.0), 2),
            'Max Länge effektiv_mm': round(state['Eff_Länge_mm'], 1),
            'Max Breite_mm': round(state['Breite_mm'], 1),
            'Max Höhe_mm': round(state['Max_Höhe_mm'], 1),
            'Max Gewicht_kg': round(state['Max_Gewicht_kg'], 1),
        })

    placements.extend(not_loaded)
    return pd.DataFrame(placements), pd.DataFrame(summary)


# -----------------------------------------------------------------------------
# V17: ruhiger Neuaufbau der Platzierlogik
# -----------------------------------------------------------------------------
def _clean_init_runtime_state(state: Dict[str, Any]) -> None:
    """Initialisiert die einfachen Lagen-/Spurwerte für die ruhige Verladelogik.

    V28: links und rechts bekommen eigene Höhenentwicklung. Damit wird nicht mehr
    künstlich versucht, die ganze Pritsche auf gleicher Lagehöhe zu halten.
    """
    base_z = float(state.get('base_wood_height', 0.0))
    state['_clean_center_y'] = float(state['Breite_mm']) / 2.0
    state['_clean_lane_x'] = {'left': 0.0, 'right': 0.0}
    state['_clean_side_z'] = {'left': base_z, 'right': base_z}
    state['_clean_side_layer_height'] = {'left': 0.0, 'right': 0.0}
    state['_clean_side_layer_has_bundle'] = {'left': False, 'right': False}
    state['_clean_layer_z'] = base_z
    state['_clean_layer_height'] = 0.0
    state['_clean_layer_has_bundle'] = False
    state['_clean_layer_units'] = 0
    state['_clean_side_toggle'] = 'left'


def _clean_effective_spacer_for_side(state: Dict[str, Any], side: str, unit: pd.Series) -> float:
    """Bestimmt die Einlage für einen einzelnen Seitenstapel."""
    side_height = float(state.get('_clean_side_layer_height', {}).get(side, 0.0))
    if side_height <= 0:
        return 0.0
    current_has_bundle = bool(state.get('_clean_side_layer_has_bundle', {}).get(side, False))
    next_is_bundle = str(unit.get('Typ', '')).strip() == 'Bund'
    if current_has_bundle or next_is_bundle:
        return float(state.get('layer_spacer_height', 0.0))
    return float(state.get('general_spacer_height', 0.0))


def _clean_start_new_side_layer(state: Dict[str, Any], side: str, unit: pd.Series, height_mm: Optional[float] = None) -> Optional[Tuple[float, float]]:
    """Startet nur auf einer Seite eine neue Lage.

    Rückgabe: (new_x, new_z) oder None wenn Höhe nicht mehr passt.
    """
    base_z = float(state.get('_clean_side_z', {}).get(side, state.get('base_wood_height', 0.0)))
    base_h = float(state.get('_clean_side_layer_height', {}).get(side, 0.0))
    spacer = _clean_effective_spacer_for_side(state, side, unit)
    check_height = float(unit['Höhe_mm'] if height_mm is None else height_mm)
    new_z = base_z + base_h + max(0.0, spacer)
    if new_z + check_height > float(state['Max_Höhe_mm']):
        return None
    return (0.0, new_z)


def _clean_start_new_common_layer(state: Dict[str, Any], unit: pd.Series, height_mm: Optional[float] = None) -> Optional[Tuple[float, float]]:
    """Startet für breite/mittige Einheiten eine gemeinsame neue Lage über beiden Seiten."""
    left_top = float(state.get('_clean_side_z', {}).get('left', 0.0)) + float(state.get('_clean_side_layer_height', {}).get('left', 0.0))
    right_top = float(state.get('_clean_side_z', {}).get('right', 0.0)) + float(state.get('_clean_side_layer_height', {}).get('right', 0.0))
    next_is_bundle = str(unit.get('Typ', '')).strip() == 'Bund'
    has_bundle = bool(state.get('_clean_side_layer_has_bundle', {}).get('left', False) or state.get('_clean_side_layer_has_bundle', {}).get('right', False) or next_is_bundle)
    spacer = float(state.get('layer_spacer_height' if has_bundle else 'general_spacer_height', 0.0))
    check_height = float(unit['Höhe_mm'] if height_mm is None else height_mm)
    new_z = max(left_top, right_top) + max(0.0, spacer)
    if new_z + check_height > float(state['Max_Höhe_mm']):
        return None
    return (0.0, new_z)


def _clean_sync_global_layer_fields(state: Dict[str, Any]) -> None:
    """Hält alte Summary-Felder mit der neuen Seitenlogik synchron."""
    left_z = float(state.get('_clean_side_z', {}).get('left', 0.0))
    right_z = float(state.get('_clean_side_z', {}).get('right', 0.0))
    left_h = float(state.get('_clean_side_layer_height', {}).get('left', 0.0))
    right_h = float(state.get('_clean_side_layer_height', {}).get('right', 0.0))
    state['_clean_layer_z'] = min(left_z, right_z)
    state['_clean_layer_height'] = max(left_z + left_h, right_z + right_h) - state['_clean_layer_z']
    state['_clean_layer_has_bundle'] = bool(state.get('_clean_side_layer_has_bundle', {}).get('left', False) or state.get('_clean_side_layer_has_bundle', {}).get('right', False))
    state['layer_max_height'] = max(left_h, right_h)
    state['current_layer_has_bundle'] = bool(state['_clean_layer_has_bundle'])


def _clean_y_for_side(platform_width: float, item_width: float, side: str, state: Optional[Dict[str, Any]] = None) -> float:
    center = platform_width / 2.0
    if state is not None and bool(state.get('Runge_aktiv', False)):
        runge_left, runge_right = _runge_zone(state)
        if side == 'left':
            return max(0.0, runge_left - item_width)
        return min(max(runge_right, 0.0), max(0.0, platform_width - item_width))
    if side == 'left':
        return max(0.0, center - item_width)
    return min(center, max(0.0, platform_width - item_width))


def _clean_try_place_on_current_layer(
    state: Dict[str, Any],
    unit: pd.Series,
    allow_beside: bool,
    allow_rotation: bool,
    allow_stack: bool = True,
) -> Optional[Dict[str, Any]]:
    """Platziert eine Einheit mit unabhängigen Höhen links/rechts.

    V126:
    - links und rechts dürfen eigene Lagenhöhen haben
    - breite Einheiten werden als gemeinsame mittige Lage behandelt
    - für jede Grundposition werden echte X-Kandidaten geprüft
    - die Schwerpunktbewertung entscheidet innerhalb gültiger Positionen stärker
      als die alte kompakte/hintenliegende X-Vorgabe.
    """
    height = float(unit['Höhe_mm'])
    weight = float(unit['Gewicht_kg'])
    platform_width = float(state['Breite_mm'])
    center = platform_width / 2.0

    best: Optional[Tuple[float, Dict[str, Any], Tuple[str, ...], float, Dict[str, Any]]] = None

    for use_length, use_width, use_height, rotation in _unit_orientations_for_state(state, unit, allow_rotation):
        if use_width > platform_width + 0.001:
            continue

        wide = bool(use_width >= platform_width * 0.75 or use_width > center + 1.0)
        if wide:
            cur_x = max(float(state['_clean_lane_x']['left']), float(state['_clean_lane_x']['right']))
            cur_z = max(float(state['_clean_side_z']['left']), float(state['_clean_side_z']['right']))
            y = max(0.0, (platform_width - use_width) / 2.0)
            candidates = []
            if can_place_stable(state, unit, cur_x, y, cur_z, use_length, use_width, use_height, weight):
                candidates.append((cur_x, cur_z, False))
            # Runge: breite/mittige Bunde dürfen erst oberhalb der Runge über die Mitte.
            # Dafür gezielt einen Kandidaten auf Runge-Höhe prüfen.
            if bool(state.get('Runge_aktiv', False)) and _crosses_runge_zone(state, y, use_width):
                rz = max(float(state.get('Rungenhoehe_mm', 2500.0)), cur_z)
                if can_place_stable(state, unit, cur_x, y, rz, use_length, use_width, use_height, weight):
                    candidates.append((cur_x, rz, True))
            if allow_stack:
                new_common = _clean_start_new_common_layer(state, unit, use_height)
                if new_common is not None:
                    nx, nz = new_common
                    candidates.append((nx, nz, True))
            if bool(state.get('prefer_length_before_stack', False)) and any(not item[2] for item in candidates):
                candidates = [item for item in candidates if not item[2]]
            for base_x, z, new_layer in candidates:
                for x in _sp_candidate_x_values_for_unit(state, base_x, use_length, y=y, width=use_width, z=z):
                    if not can_place_stable(state, unit, x, y, z, use_length, use_width, use_height, weight):
                        continue
                    # V126: nicht mehr blind kleine X-Werte bevorzugen.
                    # Entscheidend ist: gültig + Schwerpunkt näher zur echten Pritschenmitte.
                    sp_score = (
                        _state_sp_abs_delta_x(state, x, use_length, use_width, use_height, weight, unit.get('Typ', '')) * 6500.0
                        + _state_sp_abs_delta_y(state, y, use_width, weight, use_height, use_length, unit.get('Typ', '')) * 4200.0
                    )
                    support_metrics = _support_metrics_for_candidate(state, x, y, z, use_length, use_width)
                    support_score = 0.0
                    if bool(state.get('prefer_support_quality', True)):
                        support_score = (
                            (1.0 - support_metrics.get('area_ratio', 0.0)) * 8000000.0
                            + support_metrics.get('free_length_mm', 0.0) * 1800.0
                            + support_metrics.get('free_side_mm', 0.0) * 1800.0
                        )
                    compact_score = abs(float(x) - float(base_x)) * 18.0
                    score = z * 1000000.0 + support_score + sp_score + compact_score - use_width
                    candidate = {
                        'x': x, 'y': y, 'z': z, 'length': use_length, 'width': use_width,
                        'height': use_height, 'rotation': rotation, 'mode': 'breit/mittig / SP-X-Kandidaten',
                        'new_layer': new_layer, 'wide': True
                    }
                    updates = {'left': (x + use_length + float(state['gap_length']), z, use_height), 'right': (x + use_length + float(state['gap_length']), z, use_height)}
                    if best is None or score < best[0]:
                        best = (score, candidate, ('left', 'right'), x + use_length + float(state['gap_length']), updates)
            continue

        sides = ['left']
        if allow_beside:
            lx = float(state['_clean_lane_x']['left'])
            rx = float(state['_clean_lane_x']['right'])
            if abs(lx - rx) < 1.0:
                first = str(state.get('_clean_side_toggle', 'left'))
                sides = [first, 'right' if first == 'left' else 'left']
            elif lx < rx:
                sides = ['left', 'right']
            else:
                sides = ['right', 'left']

        for side in sides:
            y = _clean_y_for_side(platform_width, use_width, side, state)
            side_x = float(state['_clean_lane_x'][side])
            side_z = float(state['_clean_side_z'][side])
            candidates = []
            current_layer_x_values = _sp_candidate_x_values_for_unit(
                state, side_x, use_length, y=y, width=use_width, z=side_z
            )
            if any(
                can_place_stable(state, unit, x, y, side_z, use_length, use_width, use_height, weight)
                for x in current_layer_x_values
            ):
                candidates.append((side_x, side_z, False))
            if allow_stack:
                new_side = _clean_start_new_side_layer(state, side, unit, use_height)
                if new_side is not None:
                    nx, nz = new_side
                    candidates.append((nx, nz, True))
            if bool(state.get('prefer_length_before_stack', False)) and any(not item[2] for item in candidates):
                candidates = [item for item in candidates if not item[2]]
            for base_x, z, new_layer in candidates:
                for x in _sp_candidate_x_values_for_unit(state, base_x, use_length, y=y, width=use_width, z=z):
                    if not can_place_stable(state, unit, x, y, z, use_length, use_width, use_height, weight):
                        continue
                    other = 'right' if side == 'left' else 'left'
                    after_x = x + use_length + float(state['gap_length'])
                    balance = abs(after_x - float(state['_clean_lane_x'][other]))
                    # V126: echte Alternativpositionen für kurze Elemente wie BE71.
                    # Schwerpunkt wird stärker gewichtet, Roh-X nicht mehr als hinten/klein bevorzugt.
                    sp_score = (
                        _state_sp_abs_delta_x(state, x, use_length, use_width, use_height, weight, unit.get('Typ', '')) * 6500.0
                        + _state_sp_abs_delta_y(state, y, use_width, weight, use_height, use_length, unit.get('Typ', '')) * 4200.0
                    )
                    support_metrics = _support_metrics_for_candidate(state, x, y, z, use_length, use_width)
                    support_score = 0.0
                    if bool(state.get('prefer_support_quality', True)):
                        support_score = (
                            (1.0 - support_metrics.get('area_ratio', 0.0)) * 8000000.0
                            + support_metrics.get('free_length_mm', 0.0) * 1800.0
                            + support_metrics.get('free_side_mm', 0.0) * 1800.0
                        )
                    compact_score = abs(float(x) - float(base_x)) * 18.0
                    balance_score = balance * 0.35
                    score = z * 1000000.0 + support_score + sp_score + compact_score + balance_score
                    candidate = {
                        'x': x, 'y': y, 'z': z, 'length': use_length, 'width': use_width,
                        'height': use_height, 'rotation': rotation, 'mode': f'{side} / unabhängige Stapelhöhe / SP-X-Kandidaten',
                        'new_layer': new_layer, 'wide': False
                    }
                    updates = {side: (after_x, z, use_height)}
                    if best is None or score < best[0]:
                        best = (score, candidate, (side,), after_x, updates)

    if best is None:
        return None

    _score, cand, affected_sides, new_lane_x, side_updates = best
    state['current_z'] = cand['z']
    placement = commit_place(
        state,
        unit,
        cand['x'], cand['y'], cand['z'],
        cand['length'], cand['width'], cand['height'],
        cand['rotation'], cand['mode'],
    )

    is_bundle = str(unit.get('Typ', '')).strip() == 'Bund'
    for side, (after_x, z, h) in side_updates.items():
        if cand.get('wide') and cand.get('new_layer'):
            state['_clean_lane_x'][side] = after_x
            state['_clean_side_z'][side] = z
            state['_clean_side_layer_height'][side] = h
            state['_clean_side_layer_has_bundle'][side] = is_bundle
        elif cand.get('new_layer'):
            state['_clean_lane_x'][side] = after_x
            state['_clean_side_z'][side] = z
            state['_clean_side_layer_height'][side] = h
            state['_clean_side_layer_has_bundle'][side] = is_bundle
        else:
            state['_clean_lane_x'][side] = max(float(state['_clean_lane_x'][side]), after_x)
            state['_clean_side_layer_height'][side] = max(float(state['_clean_side_layer_height'][side]), h)
            state['_clean_side_layer_has_bundle'][side] = bool(state['_clean_side_layer_has_bundle'][side] or is_bundle)
            # side_z bleibt auf derselben Lage

    state['_clean_layer_units'] = int(state.get('_clean_layer_units', 0)) + 1
    _clean_sync_global_layer_fields(state)
    return placement


def _clean_place_unit(
    state: Dict[str, Any],
    unit: pd.Series,
    allow_beside: bool,
    allow_stack: bool,
    allow_rotation: bool,
) -> Optional[Dict[str, Any]]:
    """Platziert eine Einheit direkt mit der Seiten-/Stapel-Logik.

    Wichtig: Es gibt keine gemeinsame _clean_new_layer-Funktion mehr,
    weil links und rechts unabhängig in der Höhe aufgebaut werden dürfen.
    """
    return _clean_try_place_on_current_layer(
        state,
        unit,
        allow_beside,
        allow_rotation,
        allow_stack=allow_stack,
    )


def create_loading_plan(
    units: pd.DataFrame,
    platforms: pd.DataFrame,
    base_wood_height: float,
    layer_spacer_height: float,
    gap_length: float,
    allow_beside: bool,
    allow_stack: bool,
    allow_rotation: bool,
    bundle_order_flex_percent: float = 0.0,
    prevent_wide_on_narrow: bool = True,
    min_support_width_ratio: float = 0.80,
    max_unsupported_length_mm: float = 0.0,
    max_unsupported_side_mm: float = 0.0,
    max_unsupported_length_percent: float = 0.0,
    max_unsupported_side_percent: float = 0.0,
    prefer_length_before_stack: bool = False,
    prefer_support_quality: bool = True,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """V17: ruhiger Lagen-Verladevorschlag für eine einzelne Fuhre.

    Diese Version ersetzt die alte Cursor-Logik bewusst:
    - keine aggressive Lochfüllung,
    - keine nachträgliche Z-Spiegelung,
    - keine Einzelteile aus Bund herauslösen,
    - normale 1200er von der Y-Mitte links/rechts,
    - Restbunde nicht automatisch mittig, sondern links/rechts auf Stapel,
    - Pritschen werden fortlaufend und kompakt gefüllt.
    """
    if units.empty or platforms.empty:
        return pd.DataFrame(), pd.DataFrame()

    active_platforms = platforms[platforms['Freigabe'] == True].copy()
    states = [init_platform_state(row, base_wood_height, layer_spacer_height, gap_length) for _, row in active_platforms.iterrows()]
    for state in states:
        state['prevent_wide_on_narrow'] = bool(prevent_wide_on_narrow)
        state['min_support_width_ratio'] = max(0.0, min(1.0, float(min_support_width_ratio)))
        state['max_unsupported_length_mm'] = max(0.0, float(max_unsupported_length_mm or 0.0))
        state['max_unsupported_side_mm'] = max(0.0, float(max_unsupported_side_mm or 0.0))
        state['max_unsupported_length_percent'] = max(0.0, min(100.0, float(max_unsupported_length_percent or 0.0)))
        state['max_unsupported_side_percent'] = max(0.0, min(100.0, float(max_unsupported_side_percent or 0.0)))
        state['prefer_length_before_stack'] = bool(prefer_length_before_stack)
        state['prefer_support_quality'] = bool(prefer_support_quality)
        _clean_init_runtime_state(state)

    not_loaded: List[Dict[str, Any]] = []

    def append_not_loaded(unit: pd.Series) -> None:
        not_loaded.append({
            'Fuhre_Nr': None,
            'Fuhrenoption': '',
            'Pritschenname': '',
            'Pritsche': 'NICHT VERLADEN',
            'Einheit_ID': unit['Einheit_ID'],
            'Typ': unit['Typ'],
            'Anzahl_Bauteile': int(unit['Anzahl_Bauteile']),
            'Bauteile': unit['Bauteile'],
            'Bauteile_Liste': unit.get('Bauteile_Liste', unit.get('Bauteile', '')),
            'Ansicht_Attribut': unit.get('Ansicht_Attribut', ''),
            'Ansicht_Label': unit.get('Ansicht_Label', unit.get('Einheit_ID', '')),
            'Ansicht_Liste': unit.get('Ansicht_Liste', unit.get('Ansicht_Label', '')),
            'Einzellängen_mm': unit.get('Einzellängen_mm', ''),
            'Einzelbreiten_mm': unit.get('Einzelbreiten_mm', ''),
            'Einzelhöhen_mm': unit.get('Einzelhöhen_mm', ''),
            'Einlage_allgemein_mm': safe_number(unit.get('Einlage_allgemein_mm'), 0.0),
            'Bundeinlage_mm': safe_number(unit.get('Bundeinlage_mm'), 0.0),
            'X_mm': None,
            'Y_mm': None,
            'Z_mm': None,
            'Länge_mm': unit['Länge_mm'],
            'Breite_mm': unit['Breite_mm'],
            'Höhe_mm': unit['Höhe_mm'],
            'Drehung': None,
            'Ebene': 'nicht passend',
            'Gewicht_kg': round(float(unit['Gewicht_kg']), 2),
        })

    pending: List[pd.Series] = [row for _, row in units.iterrows()]
    flex_percent = max(0.0, min(100.0, float(bundle_order_flex_percent or 0.0)))
    lookahead_max = 1 if flex_percent <= 0.001 else max(1, int(round(1 + (flex_percent / 100.0) * 20)))
    # Kurze Vorschau: Eine Position wird nicht nur danach bewertet, ob sie
    # jetzt passt, sondern auch danach, ob die nächsten Einheiten noch sinnvoll
    # auf derselben Pritsche/Lage platziert werden können.
    lookahead_units = min(3, max(0, lookahead_max))

    while pending:
        if lookahead_max == 1 and len(states) == 1:
            # Schneller, aber ergebnisgleicher Pfad für die Pritschenblockprüfung:
            # Bei genau einer Pritsche und strikt vorgegebener Reihenfolge gibt es
            # weder eine Einheit noch eine Zielpritsche auszuwählen. Deepcopy,
            # Bewertung und Zukunftssimulation hatten daher keinen Einfluss auf
            # das Ergebnis und verdoppelten nur einen grossen Teil der Arbeit.
            unit = pending.pop(0)
            result = _clean_place_unit(
                states[0],
                unit,
                allow_beside=allow_beside,
                allow_stack=allow_stack,
                allow_rotation=allow_rotation,
            )
            if result is None:
                append_not_loaded(unit)
            continue

        placed = False
        best: Optional[Tuple[float, int, int, Dict[str, Any]]] = None
        best_state: Optional[Dict[str, Any]] = None

        search_count = min(len(pending), lookahead_max)
        for unit_idx in range(search_count):
            unit = pending[unit_idx]
            for state_idx, state in enumerate(states):
                trial_state = copy.deepcopy(state)
                result = _clean_place_unit(
                    trial_state,
                    unit,
                    allow_beside=allow_beside,
                    allow_stack=allow_stack,
                    allow_rotation=allow_rotation,
                )
                if result is None:
                    continue
                future_state = copy.deepcopy(trial_state)
                future_placed = 0
                for future_unit in pending[unit_idx + 1:unit_idx + 1 + lookahead_units]:
                    future_trial = copy.deepcopy(future_state)
                    future_result = _clean_place_unit(
                        future_trial,
                        future_unit,
                        allow_beside=allow_beside,
                        allow_stack=allow_stack,
                        allow_rotation=allow_rotation,
                    )
                    if future_result is None:
                        break
                    future_state = future_trial
                    future_placed += 1
                # Je weniger strikt die Reihenfolge ist, desto kleiner wird die Strafung
                # für vorgezogene Bunde. Die Einheit selbst bleibt immer als Bund erhalten.
                order_penalty = unit_idx * (100.0 - flex_percent) * 10000.0
                z_score = safe_number(result.get('Z_mm'), 0.0) * 1000000.0
                # V126: Roh-X nur noch schwach bewerten. Die frühere starke X-Strafe
                # hat gültige, weiter vorne liegende Schwerpunkt-Positionen wieder benachteiligt.
                x_score = safe_number(result.get('X_mm'), 0.0) * 15.0
                # Bei gleicher Lage breite/lange Bunde eher unten nehmen.
                footprint_bonus = safe_number(result.get('Breite_mm'), 0.0) * 100.0 + safe_number(result.get('Länge_mm'), 0.0) * 0.1
                used_length_score = safe_number(trial_state.get('used_length'), 0.0) * 0.25
                # V126: Schwerpunkt als echtes Entscheidungskriterium, nicht nur Anzeige.
                sp_score = (
                    _state_sp_abs_delta_x(trial_state) * 6500.0
                    + _state_sp_abs_delta_y(trial_state) * 4200.0
                )
                # Ein Kandidat, der die nächsten Einheiten blockiert, wird
                # gegenüber einer gleich niedrigen und tragfähigen Alternative
                # zurückgestellt. Die Vorschau bleibt bewusst kurz.
                future_penalty = (lookahead_units - future_placed) * 180000.0
                future_sp_score = (
                    _state_sp_abs_delta_x(future_state) * 1200.0
                    + _state_sp_abs_delta_y(future_state) * 900.0
                ) if future_placed else 0.0
                score = (
                    order_penalty + z_score + x_score + used_length_score
                    + sp_score + future_penalty + future_sp_score - footprint_bonus
                )
                if best is None or score < best[0]:
                    best = (score, unit_idx, state_idx, result)
                    best_state = trial_state

        if best is not None and best_state is not None:
            _, unit_idx, state_idx, _result = best
            states[state_idx] = best_state
            pending.pop(unit_idx)
            placed = True

        if not placed:
            unit = pending.pop(0)
            append_not_loaded(unit)

    placements: List[Dict[str, Any]] = []
    summary: List[Dict[str, Any]] = []
    for state in states:
        placements.extend(state['placements'])
        summary.append({
            'Fuhre_Nr': state['Fuhre_Nr'],
            'Fuhrenoption': state['Fuhrenoption'],
            'Pritschenname': state['Pritschenname'],
            'Pritsche': state['Pritsche'],
            'Länge genutzt_mm': round(state['used_length'], 1),
            'Breite genutzt_mm': round(state['used_width'], 1),
            'Höhe genutzt_mm': round(state['used_height'], 1),
            'Gewicht genutzt_kg': round(state['total_weight'], 2),
            'Eigengewicht Pritsche_kg': round(state.get('Eigengewicht_Pritsche_kg', 0.0), 2),
            'Gesamtgewicht inkl. Pritsche_kg': round(state['total_weight'] + state.get('Eigengewicht_Pritsche_kg', 0.0), 2),
            'Max Länge effektiv_mm': round(state['Eff_Länge_mm'], 1),
            'Max Breite_mm': round(state['Breite_mm'], 1),
            'Max Höhe_mm': round(state['Max_Höhe_mm'], 1),
            'Max Gewicht_kg': round(state['Max_Gewicht_kg'], 1),
        })

    placements.extend(not_loaded)
    return pd.DataFrame(placements), pd.DataFrame(summary)

def center_placements_geometrically(placements_df: pd.DataFrame, platforms_df: pd.DataFrame) -> pd.DataFrame:
    """Ruhige geometrische Ausrichtung der fertigen Verladung.

    Wichtig: Nicht mehr jede Lage grundsätzlich in Y mittig setzen.
    Praxisregel:
    - Untere/normale Lagen bleiben links/rechts kompakt und werden nur als Gruppe leicht zur Mitte korrigiert, wenn sie fast die ganze Breite belegen.
    - Einzelne obere Restbunde werden NICHT automatisch mittig gesetzt.
    - Nur echte breite Elemente/Bunde, die links/rechts nicht sinnvoll aufgeteilt werden können, werden mittig gesetzt.
    - In X wird die Lage weiterhin als Gruppe mittig auf die nutzbare Pritschenlänge gelegt.
    """
    if placements_df.empty or platforms_df.empty:
        return placements_df

    result = placements_df.copy()
    if 'Pritsche' not in result.columns:
        return result

    numeric_cols = ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm']
    for col in numeric_cols:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')

    platform_lookup = {str(row.get('Pritsche', '')): row for _, row in platforms_df.iterrows()}
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}

    for platform_name, platform_row in platform_lookup.items():
        if not platform_name or platform_name == 'NICHT VERLADEN':
            continue

        eff_length = (
            safe_number(platform_row.get('Länge_mm'))
            + safe_number(platform_row.get('Überhang_vorne_mm'))
            + safe_number(platform_row.get('Überhang_hinten_mm'))
        )
        platform_width = safe_number(platform_row.get('Breite_mm'))
        if eff_length <= 0 or platform_width <= 0:
            continue

        mask_platform = (
            result['Pritsche'].astype(str).eq(platform_name)
            & result['X_mm'].notna()
            & result['Y_mm'].notna()
            & result['Z_mm'].notna()
            & result['Länge_mm'].notna()
            & result['Breite_mm'].notna()
        )
        if not mask_platform.any():
            continue

        non_helper_mask = mask_platform & ~result.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
        layer_keys = result.loc[mask_platform, 'Z_mm'].round(1).unique().tolist()
        if not layer_keys:
            continue

        # X nicht mehr je Lage separat mittig schieben. Das hatte in der Seitenansicht
        # scheinbare Löcher/Überstände erzeugt, weil obere Lagen unabhängig von den
        # tragenden unteren Lagen verschoben wurden. Die ganze Ladung wird als Block
        # auf der Pritsche zentriert; die Lagen bleiben zueinander stabil.
        global_x0 = result.loc[mask_platform, 'X_mm'].min()
        global_x1 = (result.loc[mask_platform, 'X_mm'] + result.loc[mask_platform, 'Länge_mm']).max()
        global_span_x = global_x1 - global_x0
        if 0 < global_span_x <= eff_length:
            global_shift_x = (eff_length - global_span_x) / 2 - global_x0
            result.loc[mask_platform, 'X_mm'] = (result.loc[mask_platform, 'X_mm'] + global_shift_x).round(1)

        # Oberste echte Bauteil-/Bundlage. Hilfszeilen zählen nicht als obere Restlage.
        if non_helper_mask.any():
            top_layer_key = float(result.loc[non_helper_mask, 'Z_mm'].round(1).max())
        else:
            top_layer_key = float(max(layer_keys))

        for layer_key in layer_keys:
            layer_mask = mask_platform & result['Z_mm'].round(1).eq(layer_key)
            if not layer_mask.any():
                continue

            x0 = result.loc[layer_mask, 'X_mm'].min()
            x1 = (result.loc[layer_mask, 'X_mm'] + result.loc[layer_mask, 'Länge_mm']).max()
            y0 = result.loc[layer_mask, 'Y_mm'].min()
            y1 = (result.loc[layer_mask, 'Y_mm'] + result.loc[layer_mask, 'Breite_mm']).max()
            span_x = x1 - x0
            span_y = y1 - y0

            # X wurde bereits global als ganze Ladung zentriert. Dadurch entsteht die
            # Verladung in der Länge ruhiger von der Mitte aus und nicht einseitig bündig.
            # Je-Lage-X-Verschiebung bleibt bewusst aus, damit unten keine unnötigen
            # Löcher und oben keine scheinbaren Überschneidungen entstehen.

            # Y: nicht jede Lage mittig machen. Nur vollständige Breitenlagen leicht zentrieren,
            # breite Einzelteile mittig setzen oder die oberste Restlage mittig setzen.
            real_rows = result.loc[layer_mask & ~result.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)]
            real_count = len(real_rows)
            is_top_real_layer = abs(float(layer_key) - top_layer_key) < 0.1
            almost_full_width = span_y >= platform_width * 0.90
            has_wide_single = False
            if real_count == 1:
                only_width = safe_number(real_rows.iloc[0].get('Breite_mm'), 0.0)
                # Erst ab echter Breite mittig. Normale 1200er/1180er Restbunde
                # bleiben auf links oder rechts und werden NICHT in die Mitte gezogen.
                has_wide_single = only_width >= platform_width * 0.75
            # Normale 1200er bleiben links/rechts an der Pritschenmitte.
            # Mittig nur: fast volle Breite oder wirklich breite Einzelteile.
            # Oberste Restbunde werden bewusst NICHT mehr automatisch mittig gesetzt.
            center_y = bool(almost_full_width or has_wide_single)

            if center_y and 0 < span_y <= platform_width:
                shift_y = (platform_width - span_y) / 2 - y0
                result.loc[layer_mask, 'Y_mm'] = (result.loc[layer_mask, 'Y_mm'] + shift_y).round(1)
            else:
                # Nicht mehr auf Y=0 zurückschieben. Sonst wird eine korrekt rechts
                # platzierte Lage fälschlich nach links gezogen.
                pass

            if 'Ebene' in result.columns:
                result.loc[layer_mask, 'Ebene'] = result.loc[layer_mask, 'Ebene'].astype(str).apply(
                    lambda v: v if 'ruhig ausgerichtet' in v.lower() else f'{v} / ruhig ausgerichtet'
                )

    return result


def center_length_groups_from_platform_center(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    avoid_unnecessary_overhang: bool = False,
) -> pd.DataFrame:
    """Richtet Stapelgruppen in X wieder von der Pritschenmitte aus.

    V28:
    - Die Ladung wird in der Länge nicht an einer Stirnseite bündig aufgebaut.
    - Jede echte Stapelgruppe wird in X um die Pritschenmitte gesetzt.
    - Seitenansichten werden danach seitenbezogen gefiltert, damit linke und
      rechte Stapel nicht mehr optisch ineinanderlaufen.
    """
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()

    result = placements_df.copy()
    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm']:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')

    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    platform_lookup = {str(r.get('Pritsche', '')): r for _, r in platforms_df.iterrows()}

    def _direct_support_ratios(df: pd.DataFrame, idxs: List[Any], prow: pd.Series) -> List[float]:
        """Bewertet die jeweils höchste reale Tragfläche direkt unter den Zeilen."""
        ratios: List[float] = []
        pname_local = str(prow.get('Pritsche', ''))
        base_height_local = safe_number(prow.get('Kantholz_erste_Lage_mm'), 0.0)
        deck_x0 = safe_number(prow.get('Überhang_hinten_mm'), 0.0)
        deck_x1 = deck_x0 + safe_number(prow.get('Länge_mm'), 0.0)
        deck_y1 = safe_number(prow.get('Breite_mm'), 0.0)
        support_rows = df[
            df['Pritsche'].astype(str).eq(pname_local)
            & df['X_mm'].notna()
            & df['Y_mm'].notna()
            & df['Z_mm'].notna()
            & ~df.get('Typ', pd.Series(dtype=str)).astype(str).isin({'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'})
        ].copy()
        for idx in idxs:
            row = df.loc[idx]
            x0 = safe_number(row.get('X_mm'), 0.0)
            y0 = safe_number(row.get('Y_mm'), 0.0)
            z0 = safe_number(row.get('Z_mm'), 0.0)
            length = safe_number(row.get('Länge_mm'), 0.0)
            item_width = safe_number(row.get('Breite_mm'), 0.0)
            footprint = max(1.0, length * item_width)
            x1, y1 = x0 + length, y0 + item_width
            if z0 <= base_height_local + 1.0:
                area = max(0.0, min(x1, deck_x1) - max(x0, deck_x0)) * max(0.0, min(y1, deck_y1) - max(y0, 0.0))
                ratios.append(max(0.0, min(1.0, area / footprint)))
                continue

            overlaps: List[Tuple[float, Tuple[float, float, float, float]]] = []
            for support_idx, support in support_rows.iterrows():
                if support_idx == idx:
                    continue
                support_top = safe_number(support.get('Z_mm'), 0.0) + safe_number(support.get('Höhe_mm'), 0.0)
                if support_top > z0 + 1.0:
                    continue
                sx0 = safe_number(support.get('X_mm'), 0.0)
                sy0 = safe_number(support.get('Y_mm'), 0.0)
                sx1 = sx0 + safe_number(support.get('Länge_mm'), 0.0)
                sy1 = sy0 + safe_number(support.get('Breite_mm'), 0.0)
                ox0, ox1 = max(x0, sx0), min(x1, sx1)
                oy0, oy1 = max(y0, sy0), min(y1, sy1)
                if ox1 > ox0 and oy1 > oy0:
                    overlaps.append((support_top, (ox0, ox1, oy0, oy1)))
            if not overlaps:
                ratios.append(0.0)
                continue
            top = max(item[0] for item in overlaps)
            rects = [rect for support_top, rect in overlaps if abs(support_top - top) <= 2.0]
            ratios.append(max(0.0, min(1.0, _rect_union_area(rects) / footprint)))
        return ratios

    for pname, prow in platform_lookup.items():
        eff_length = (
            safe_number(prow.get('Länge_mm'))
            + safe_number(prow.get('Überhang_vorne_mm'))
            + safe_number(prow.get('Überhang_hinten_mm'))
        )
        width = safe_number(prow.get('Breite_mm'), 0.0)
        base_height = safe_number(prow.get('Kantholz_erste_Lage_mm'), 0.0)
        if eff_length <= 0 or width <= 0:
            continue

        mask = (
            result['Pritsche'].astype(str).eq(pname)
            & result['X_mm'].notna()
            & result['Y_mm'].notna()
            & result['Z_mm'].notna()
            & result['Länge_mm'].notna()
            & ~result.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
        )
        if not mask.any():
            continue

        subset = result.loc[mask].copy()

        # V120: X-Ausrichtung nicht mehr je Breiten-Seite trennen.
        # Das frühere Gruppieren nach Z+links/rechts/mittig konnte breite Elemente
        # (z. B. BE53) unabhängig von den Nachbarelementen verschieben und dadurch
        # scheinbare/echte X-Überlappungen in derselben Lage erzeugen.
        # Darum bleibt jede komplette Z-Lage in X zusammen und wird als Ganzes
        # ausgerichtet. So bleiben die echten Längenabstände erhalten.
        subset['_x_center_group'] = subset['Z_mm'].round(1).astype(str)

        ordered_layer_keys = sorted(
            subset['_x_center_group'].dropna().unique().tolist(),
            key=lambda value: float(value),
        )
        initial_weight_center_keys = set(ordered_layer_keys[:6])
        platform_center_x = (
            safe_number(prow.get('Überhang_hinten_mm'), 0.0)
            + safe_number(prow.get('Länge_mm'), 0.0) / 2.0
        )

        for _group_key, grp in subset.groupby('_x_center_group', sort=False):
            group_z = float(pd.to_numeric(grp['Z_mm'], errors='coerce').fillna(0.0).min())
            idxs = grp.index.tolist()
            x0 = float(result.loc[idxs, 'X_mm'].min())
            x1 = float((result.loc[idxs, 'X_mm'] + result.loc[idxs, 'Länge_mm']).max())
            span = x1 - x0
            if span <= 0 or span > eff_length:
                continue

            # Die untersten sechs echten Lagen werden nicht nur geometrisch,
            # sondern nach ihrem tatsächlichen Gewichtsschwerpunkt ausgerichtet.
            # So wirkt die X-Ausrichtung bereits im Fundament der Ladung und
            # nicht erst bei den oberen Restlagen.
            if _group_key in initial_weight_center_keys:
                layer_weights = pd.to_numeric(
                    grp.get('Gewicht_kg', pd.Series(index=grp.index, dtype=float)),
                    errors='coerce',
                ).fillna(0.0)
                fallback_weights = (
                    pd.to_numeric(grp['Länge_mm'], errors='coerce').fillna(0.0)
                    * pd.to_numeric(grp['Breite_mm'], errors='coerce').fillna(0.0)
                    * pd.to_numeric(grp['Höhe_mm'], errors='coerce').fillna(0.0)
                    / 1_000_000.0
                )
                layer_weights = layer_weights.where(layer_weights > 0, fallback_weights)
                weight_sum = float(layer_weights.sum())
                if weight_sum > 0:
                    centers = (
                        pd.to_numeric(grp['X_mm'], errors='coerce').fillna(0.0)
                        + pd.to_numeric(grp['Länge_mm'], errors='coerce').fillna(0.0) / 2.0
                    )
                    layer_center_x = float((centers * layer_weights).sum() / weight_sum)
                    desired_shift = platform_center_x - layer_center_x
                else:
                    desired_shift = (
                        platform_center_x - (x0 + x1) / 2.0
                        if avoid_unnecessary_overhang
                        else (eff_length - span) / 2.0 - x0
                    )
            else:
                desired_shift = (
                    platform_center_x - (x0 + x1) / 2.0
                    if avoid_unnecessary_overhang
                    else (eff_length - span) / 2.0 - x0
                )

            # Auch bei einer gewichteten Ausrichtung bleibt die Lage vollständig
            # innerhalb des erlaubten X-Bereichs.
            if avoid_unnecessary_overhang and span <= safe_number(prow.get('Länge_mm'), 0.0) + 0.1:
                deck_x0 = safe_number(prow.get('Überhang_hinten_mm'), 0.0)
                deck_x1 = deck_x0 + safe_number(prow.get('Länge_mm'), 0.0)
                shift = max(deck_x0 - x0, min(deck_x1 - x1, desired_shift))
            else:
                shift = max(-x0, min(eff_length - x1, desired_shift))
            if abs(shift) < 0.1:
                continue

            new_x0 = x0 + shift
            new_x1 = x1 + shift
            if new_x0 < 0:
                shift -= new_x0
            if new_x1 > eff_length:
                shift -= (new_x1 - eff_length)

            # Bereits geplante, an ein Element gebundene Auflager werden mit der
            # zugehörigen Lage verschoben. Dadurch prüft die nachfolgende
            # Auflagebewertung die tatsächliche Tragkette und nicht die alte
            # Position des Einlegeholzes.
            shift_idxs = list(idxs)
            if 'Auflager_fuer' in result.columns and 'Einheit_ID' in result.columns:
                parent_ids = set(result.loc[idxs, 'Einheit_ID'].astype(str).tolist())
                attached_support_mask = (
                    result['Auflager_fuer'].astype(str).isin(parent_ids)
                    & result['Pritsche'].astype(str).eq(pname)
                )
                shift_idxs.extend(result.index[attached_support_mask].tolist())
                shift_idxs = list(dict.fromkeys(shift_idxs))

            # Bei oberen Lagen darf die optische Zentrierung die reale Auflage
            # nicht verschlechtern. Damit bleiben z. B. FE10/FE13 gemeinsam über
            # der besseren hinteren Tragfläche, während eine nachweislich bessere
            # Zentrierung weiterhin zulässig ist.
            if group_z > base_height + 1.0 and abs(shift) >= 0.1:
                before_ratios = _direct_support_ratios(result, idxs, prow)
                candidate = result.copy()
                candidate.loc[shift_idxs, 'X_mm'] = (candidate.loc[shift_idxs, 'X_mm'] + shift).round(1)
                after_ratios = _direct_support_ratios(candidate, idxs, prow)
                before_sum = sum(before_ratios)
                after_sum = sum(after_ratios)
                before_min = min(before_ratios) if before_ratios else 0.0
                after_min = min(after_ratios) if after_ratios else 0.0
                if after_sum + 1e-6 < before_sum or after_min + 1e-6 < before_min:
                    continue

            result.loc[shift_idxs, 'X_mm'] = (result.loc[shift_idxs, 'X_mm'] + shift).round(1)
            if 'Ebene' in result.columns:
                result.loc[shift_idxs, 'Ebene'] = result.loc[shift_idxs, 'Ebene'].astype(str).apply(
                    lambda v: v if 'X mittig je Stapel' in v else f'{v} / X mittig je Stapel'
                )

    return result


def shift_x_to_use_front_overhang(placements_df: pd.DataFrame, platforms_df: pd.DataFrame) -> pd.DataFrame:
    """V120: Fertige Ladung je Pritsche in X-Richtung auf echte Pritschenmitte ausrichten.

    Der Schwerpunkt wird über die ganze Ladung inkl. Überhang berechnet. Verschoben
    wird aber nur innerhalb der tatsächlich erlaubten Grenzen:
    - passt die Ladung auf die physische Pritsche, bleibt sie auf der Pritsche;
    - braucht sie Überhang, darf sie nur innerhalb der erlaubten Überhänge wandern.

    Wichtig: Es wird nicht neu verladen und keine Reihenfolge geändert. Es wird nur
    die komplette Fuhre als Block in X verschoben, damit der Ladungsschwerpunkt so
    nah wie möglich an die echte Pritschenmitte kommt.
    """
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()

    result = placements_df.copy()
    if 'Pritsche' not in result.columns:
        return result

    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg']:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')

    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    platform_lookup = {str(row.get('Pritsche', '')): row for _, row in platforms_df.iterrows()}

    for pname, prow in platform_lookup.items():
        if not pname or pname == 'NICHT VERLADEN':
            continue

        base_len = safe_number(prow.get('Länge_mm'), 0.0)
        front_allow = safe_number(prow.get('Überhang_vorne_mm'), 0.0)
        back_allow = safe_number(prow.get('Überhang_hinten_mm'), 0.0)
        eff_len = base_len + front_allow + back_allow
        if base_len <= 0 or eff_len <= 0:
            continue

        mask_all = (
            result['Pritsche'].astype(str).eq(pname)
            & result['X_mm'].notna()
            & result['Länge_mm'].notna()
        )
        mask_real = mask_all & ~result.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
        if not mask_real.any():
            continue

        load_x0 = float(result.loc[mask_real, 'X_mm'].min())
        load_x1 = float((result.loc[mask_real, 'X_mm'] + result.loc[mask_real, 'Länge_mm']).max())
        load_len = load_x1 - load_x0
        if load_len <= 0 or load_len > eff_len + 0.1:
            continue

        platform_x0 = back_allow
        platform_x1 = back_allow + base_len
        platform_center_x = platform_x0 + base_len / 2.0

        # Zulässiger Verschiebebereich für den kompletten Ladungsblock.
        if load_len <= base_len + 0.1:
            # Keine unnötigen Überhänge erzeugen, wenn die Ladung auf die Pritsche passt.
            min_x0 = platform_x0
            max_x0 = platform_x1 - load_len
        else:
            # Überhang ist nötig: nur innerhalb der erlaubten Überhangreserve bewegen.
            min_x0 = max(0.0, platform_x0 - back_allow)
            max_x0 = min(eff_len - load_len, platform_x1 + front_allow - load_len)
        if max_x0 < min_x0:
            min_x0, max_x0 = max_x0, min_x0

        # Schwerpunkt der echten Ladung inkl. Überhang berechnen.
        real = result.loc[mask_real].copy()
        weights = pd.to_numeric(real.get('Gewicht_kg'), errors='coerce').fillna(0.0)
        if float(weights.sum()) <= 0:
            weights = pd.to_numeric(real.get('Länge_mm'), errors='coerce').fillna(0.0) * pd.to_numeric(real.get('Breite_mm'), errors='coerce').fillna(0.0)
        total_w = float(weights.sum())
        if total_w <= 0:
            sp_x = (load_x0 + load_x1) / 2.0
        else:
            centers = pd.to_numeric(real.get('X_mm'), errors='coerce').fillna(0.0) + pd.to_numeric(real.get('Länge_mm'), errors='coerce').fillna(0.0) / 2.0
            sp_x = float((centers * weights).sum() / total_w)

        # Idealer Shift: SP auf echte Pritschenmitte. Dann auf Grenzen begrenzen.
        desired_shift = platform_center_x - sp_x
        desired_x0 = load_x0 + desired_shift
        target_x0 = max(min_x0, min(max_x0, desired_x0))
        shift = target_x0 - load_x0
        if abs(shift) < 0.1:
            continue

        result.loc[mask_all, 'X_mm'] = (result.loc[mask_all, 'X_mm'] + shift).round(1)
        if 'Ebene' in result.columns:
            result.loc[mask_all, 'Ebene'] = result.loc[mask_all, 'Ebene'].astype(str).apply(
                lambda v: v if 'SP zur Pritschenmitte' in v else f'{v} / SP zur Pritschenmitte'
            )

    return result


def improve_longitudinal_weight_balance(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    gap_mm: float = 0.0,
    max_swaps_per_platform: int = 12,
    min_improve_mm: float = 25.0,
) -> pd.DataFrame:
    """V123: Gewicht innerhalb einer fertigen Fuhre längs besser zur echten Pritschenmitte bringen.

    Ziel: Wenn die ganze Fuhre wegen ausgeschöpfter Überhänge nicht mehr als Block
    verschoben werden kann, werden nur sehr konservative X-Tausche innerhalb derselben
    Z-Lage geprüft. Ein Tausch wird nur übernommen, wenn:
    - der Schwerpunkt-Abstand zur echten Pritschenmitte kleiner wird,
    - die erlaubte Gesamtlänge nicht überschritten wird,
    - keine echte X/Y/Z-Kollision entsteht,
    - Y- und Z-Lage unverändert bleiben.

    Damit wird nicht global neu optimiert und keine Zusatzfuhre erzeugt. Es wird nur
    versucht, schwere Elemente derselben Lage eher Richtung vorne und leichtere eher
    Richtung hinten zu tauschen, falls das geometrisch gültig ist.
    """
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()

    result = placements_df.copy()
    if 'Pritsche' not in result.columns:
        return result

    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg']:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')

    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    p_lookup = {str(r.get('Pritsche', '')): r for _, r in platforms_df.iterrows()}

    def _weight_for_row(row: pd.Series) -> float:
        w = safe_number(row.get('Gewicht_kg'), 0.0)
        if w > 0:
            return w
        return max(0.0, safe_number(row.get('Länge_mm'), 0.0) * safe_number(row.get('Breite_mm'), 0.0) * safe_number(row.get('Höhe_mm'), 0.0) / 1_000_000.0)

    def _platform_bounds_ok(df: pd.DataFrame, pname: str, prow: pd.Series) -> bool:
        eff_len = safe_number(prow.get('Länge_mm'), 0.0) + safe_number(prow.get('Überhang_vorne_mm'), 0.0) + safe_number(prow.get('Überhang_hinten_mm'), 0.0)
        width = safe_number(prow.get('Breite_mm'), 0.0)
        mask = df['Pritsche'].astype(str).eq(pname) & df['X_mm'].notna() & df['Y_mm'].notna()
        if not mask.any():
            return True
        x0 = pd.to_numeric(df.loc[mask, 'X_mm'], errors='coerce').fillna(0.0)
        x1 = x0 + pd.to_numeric(df.loc[mask, 'Länge_mm'], errors='coerce').fillna(0.0)
        y0 = pd.to_numeric(df.loc[mask, 'Y_mm'], errors='coerce').fillna(0.0)
        y1 = y0 + pd.to_numeric(df.loc[mask, 'Breite_mm'], errors='coerce').fillna(0.0)
        if eff_len > 0 and (float(x0.min()) < -0.1 or float(x1.max()) > eff_len + 0.1):
            return False
        if width > 0 and (float(y0.min()) < -0.1 or float(y1.max()) > width + 0.1):
            return False
        return True

    def _candidate_ok(df: pd.DataFrame, pname: str, prow: pd.Series) -> bool:
        if not _platform_bounds_ok(df, pname, prow):
            return False
        # Echte Kollisionen nach dem Tausch dürfen nicht entstehen.
        check_platforms = pd.DataFrame([prow])
        conflicts = find_geometry_conflicts(df[df['Pritsche'].astype(str).eq(pname)].copy(), check_platforms)
        return conflicts is None or conflicts.empty

    for pname, prow in p_lookup.items():
        if not pname or pname == 'NICHT VERLADEN':
            continue
        if safe_number(prow.get('Länge_mm'), 0.0) <= 0:
            continue
        base_height = safe_number(prow.get('Kantholz_erste_Lage_mm'), 0.0)

        mask_real = (
            result['Pritsche'].astype(str).eq(pname)
            & result['X_mm'].notna()
            & result['Y_mm'].notna()
            & result['Z_mm'].notna()
            & result['Länge_mm'].notna()
            & result['Breite_mm'].notna()
            & result['Höhe_mm'].notna()
            & ~result.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
        )
        if mask_real.sum() < 2:
            continue

        for _pass in range(int(max_swaps_per_platform)):
            cog_now = _load_center_of_gravity_values_for_platform(result, prow)
            current_delta = safe_number(cog_now.get('Schwerpunkt_Abstand_X_mm'), 0.0)
            current_abs = abs(current_delta)
            if current_abs < min_improve_mm:
                break

            sub = result.loc[mask_real].copy()
            best: Optional[Tuple[float, pd.DataFrame, Any, Any]] = None

            for _z_key, grp in sub.groupby(sub['Z_mm'].round(1), sort=False):
                # Schwerpunkt-Tausche dürfen obere Bauteile nicht von ihrer
                # tragenden unteren Geometrie lösen. Dort ist Auflage wichtiger
                # als eine kleine Schwerpunktverbesserung.
                group_z = float(pd.to_numeric(grp['Z_mm'], errors='coerce').fillna(0.0).min())
                if group_z > base_height + 1.0:
                    continue
                idxs = grp.index.tolist()
                if len(idxs) < 2:
                    continue
                for pos_i in range(len(idxs)):
                    i = idxs[pos_i]
                    ri = result.loc[i]
                    li = safe_number(ri.get('Länge_mm'), 0.0)
                    if li <= 0:
                        continue
                    ci = safe_number(ri.get('X_mm'), 0.0) + li / 2.0
                    wi = _weight_for_row(ri)
                    for j in idxs[pos_i + 1:]:
                        rj = result.loc[j]
                        lj = safe_number(rj.get('Länge_mm'), 0.0)
                        if lj <= 0:
                            continue
                        cj = safe_number(rj.get('X_mm'), 0.0) + lj / 2.0
                        wj = _weight_for_row(rj)
                        if abs(ci - cj) < 10.0 or abs(wi - wj) <= 0.01:
                            continue

                        # Nur tauschen, wenn das schwerere Element in Richtung Zielmitte wandert.
                        # current_delta < 0: Schwerpunkt liegt intern zu weit hinten -> schwere Teile nach vorne (größeres X).
                        # current_delta > 0: Schwerpunkt liegt intern zu weit vorne -> schwere Teile nach hinten (kleineres X).
                        heavy_i = wi >= wj
                        if current_delta < 0:
                            helps_direction = (heavy_i and ci < cj) or ((not heavy_i) and cj < ci)
                        else:
                            helps_direction = (heavy_i and ci > cj) or ((not heavy_i) and cj > ci)
                        if not helps_direction:
                            continue

                        # Variante A: Mittelpunkt tauschen. Das erhält die Lagefolge besser, auch wenn Längen unterschiedlich sind.
                        candidate_positions = [
                            (cj - li / 2.0, ci - lj / 2.0),
                            # Variante B: Startpunkte tauschen als Fallback.
                            (safe_number(rj.get('X_mm'), 0.0), safe_number(ri.get('X_mm'), 0.0)),
                        ]
                        for new_x_i, new_x_j in candidate_positions:
                            tmp = result.copy()
                            tmp.loc[i, 'X_mm'] = round(float(new_x_i), 1)
                            tmp.loc[j, 'X_mm'] = round(float(new_x_j), 1)
                            if not _candidate_ok(tmp, pname, prow):
                                continue
                            cog_tmp = _load_center_of_gravity_values_for_platform(tmp, prow)
                            new_abs = abs(safe_number(cog_tmp.get('Schwerpunkt_Abstand_X_mm'), current_delta))
                            improve = current_abs - new_abs
                            if improve < min_improve_mm:
                                continue
                            if best is None or improve > best[0]:
                                best = (improve, tmp, i, j)

            if best is None:
                break

            _improve, tmp_best, idx_a, idx_b = best
            result = tmp_best
            if 'Ebene' in result.columns:
                for idx in [idx_a, idx_b]:
                    v = str(result.loc[idx, 'Ebene'])
                    if 'SP-Gewicht längs korrigiert' not in v:
                        result.loc[idx, 'Ebene'] = f'{v} / SP-Gewicht längs korrigiert'

    return result

@with_compaction_budget
def compact_adjacent_loading_layers(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    gap_mm: float = 0.0,
    max_moves_per_platform: int = 40,
    max_candidate_checks_per_platform: int = 800,
    bundles_only: bool = False,
) -> pd.DataFrame:
    """Verdichtet benachbarte Lagen mit vollständiger Sicherheitsprüfung.

    Einheiten dürfen nur auf tiefere, bereits vorhandene Auflagehöhen wechseln.
    Kandidaten nutzen Bauteilkanten in X und Y; Reihenfolge, Plattform, Drehung
    und Abmessungen bleiben unverändert.
    """
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()

    result = clean_placements_dataframe(placements_df)
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    p_lookup = {str(row.get('Pritsche', '')): row for _, row in platforms_df.iterrows()}

    def real_rows(df: pd.DataFrame, pname: str) -> pd.DataFrame:
        return df[
            df['Pritsche'].astype(str).eq(pname)
            & df['X_mm'].notna() & df['Y_mm'].notna() & df['Z_mm'].notna()
            & df['Länge_mm'].notna() & df['Breite_mm'].notna() & df['Höhe_mm'].notna()
            & ~df.get('Typ', pd.Series(index=df.index, dtype=str)).astype(str).isin(helper_types)
        ].copy()

    def overlaps_xy(a: pd.Series, b: pd.Series) -> bool:
        return (
            _axis_overlap_mm(
                safe_number(a.get('X_mm')), safe_number(a.get('X_mm')) + safe_number(a.get('Länge_mm')),
                safe_number(b.get('X_mm')), safe_number(b.get('X_mm')) + safe_number(b.get('Länge_mm')),
            ) > 0
            and _axis_overlap_mm(
                safe_number(a.get('Y_mm')), safe_number(a.get('Y_mm')) + safe_number(a.get('Breite_mm')),
                safe_number(b.get('Y_mm')), safe_number(b.get('Y_mm')) + safe_number(b.get('Breite_mm')),
            ) > 0
        )

    def blocking_relations(real: pd.DataFrame) -> set:
        relations = set()
        for i, upper in real.iterrows():
            for j, lower in real.iterrows():
                if i == j or not overlaps_xy(upper, lower):
                    continue
                if safe_number(upper.get('Z_mm')) >= (
                    safe_number(lower.get('Z_mm')) + safe_number(lower.get('Höhe_mm')) - 1.0
                ):
                    relations.add((
                        str(upper.get('Einheit_ID', i)),
                        str(lower.get('Einheit_ID', j)),
                    ))
        return relations

    def support_metrics(
        real: pd.DataFrame,
        row: pd.Series,
        prow: pd.Series,
        helpers: Optional[pd.DataFrame] = None,
    ) -> Dict[str, float]:
        x0, y0, z0 = safe_number(row.get('X_mm')), safe_number(row.get('Y_mm')), safe_number(row.get('Z_mm'))
        length, width = safe_number(row.get('Länge_mm')), safe_number(row.get('Breite_mm'))
        x1, y1 = x0 + length, y0 + width
        base_z = safe_number(prow.get('Kantholz_erste_Lage_mm'), 0.0)
        rects: List[Tuple[float, float, float, float]] = []
        if z0 <= base_z + 1.0:
            deck_x0 = safe_number(prow.get('Überhang_hinten_mm'), 0.0)
            deck_x1 = deck_x0 + safe_number(prow.get('Länge_mm'), 0.0)
            rect = (
                max(x0, deck_x0), min(x1, deck_x1),
                max(y0, 0.0), min(y1, safe_number(prow.get('Breite_mm'), 0.0)),
            )
            if rect[1] > rect[0] and rect[3] > rect[2]:
                rects.append(rect)
        else:
            for idx, lower in real.iterrows():
                if idx == row.name:
                    continue
                lower_top = safe_number(lower.get('Z_mm')) + safe_number(lower.get('Höhe_mm'))
                if abs(lower_top - z0) > 2.0:
                    continue
                lx0, ly0 = safe_number(lower.get('X_mm')), safe_number(lower.get('Y_mm'))
                rect = (
                    max(x0, lx0), min(x1, lx0 + safe_number(lower.get('Länge_mm'))),
                    max(y0, ly0), min(y1, ly0 + safe_number(lower.get('Breite_mm'))),
                )
                if rect[1] > rect[0] and rect[3] > rect[2]:
                    rects.append(rect)
            if helpers is not None and not helpers.empty:
                for _, lower in helpers.iterrows():
                    lower_top = safe_number(lower.get('Z_mm')) + safe_number(lower.get('Höhe_mm'))
                    if abs(lower_top - z0) > 2.0:
                        continue
                    lx0, ly0 = safe_number(lower.get('X_mm')), safe_number(lower.get('Y_mm'))
                    rect = (
                        max(x0, lx0), min(x1, lx0 + safe_number(lower.get('Länge_mm'))),
                        max(y0, ly0), min(y1, ly0 + safe_number(lower.get('Breite_mm'))),
                    )
                    if rect[1] > rect[0] and rect[3] > rect[2]:
                        rects.append(rect)
        return {
            'area_ratio': _rect_union_area(rects) / max(1.0, length * width),
            'free_length_mm': _edge_free_span_mm(x0, x1, [(r[0], r[1]) for r in rects]),
            'free_side_mm': _edge_free_span_mm(y0, y1, [(r[2], r[3]) for r in rects]),
        }

    def variant_ok(
        candidate: pd.DataFrame,
        pname: str,
        prow: pd.Series,
        original_relations: set,
        original_cog: Dict[str, float],
        original_support: Dict[str, Dict[str, float]],
    ) -> bool:
        real = real_rows(candidate, pname)
        eff_length = (
            safe_number(prow.get('Länge_mm')) + safe_number(prow.get('Überhang_vorne_mm'))
            + safe_number(prow.get('Überhang_hinten_mm'))
        )
        platform_width = safe_number(prow.get('Breite_mm'))
        max_height = safe_number(prow.get('Max_Höhe_mm'))
        state = init_platform_state(prow, safe_number(prow.get('Kantholz_erste_Lage_mm')), 0.0, gap_mm)
        for _, row in real.iterrows():
            x, y, z = safe_number(row.get('X_mm')), safe_number(row.get('Y_mm')), safe_number(row.get('Z_mm'))
            length, width, height = (
                safe_number(row.get('Länge_mm')), safe_number(row.get('Breite_mm')), safe_number(row.get('Höhe_mm'))
            )
            if x < -0.1 or y < -0.1 or z < -0.1 or x + length > eff_length + 0.1:
                return False
            if y + width > platform_width + 0.1 or z + height > max_height + 0.1:
                return False
            if _blocked_by_runge(state, y, z, width):
                return False
        conflicts = find_geometry_conflicts(real, pd.DataFrame([prow]))
        if conflicts is not None and not conflicts.empty:
            return False
        # Geplante Unterbauten und Einlagen sind reale Körper. Ein anderes
        # Bauteil darf nach der Verdichtung nicht in sie hinein verschoben werden.
        helper_rows = candidate[
            candidate['Pritsche'].astype(str).eq(pname)
            & candidate.get('Typ', pd.Series(index=candidate.index, dtype=str)).astype(str).isin(helper_types)
            & candidate['X_mm'].notna() & candidate['Y_mm'].notna() & candidate['Z_mm'].notna()
        ]
        for _, load_row in real.iterrows():
            load_box = _row_box_values(load_row)
            if load_box is None:
                continue
            for _, helper_row in helper_rows.iterrows():
                helper_box = _row_box_values(helper_row)
                if helper_box is not None and _boxes_overlap_3d(load_box, helper_box, tol=1.0):
                    return False

        min_ratio = max(0.0, min(1.0, safe_number(
            prow.get('Mindest_Stützbreite_%', prow.get('Mindest_Stuetzbreite_%')), 35.0
        ) / 100.0))
        max_free_length_pct = max(0.0, safe_number(prow.get('Max_freier_Überhang_Länge_%'), 0.0))
        max_free_side_pct = max(0.0, safe_number(
            prow.get('Max_freier_Überhang_seitlich_%', prow.get('Max_freier_Überhang_Seite_%')),
            0.0,
        ))
        for _, row in real.sort_values('Z_mm', kind='stable').iterrows():
            metrics = support_metrics(real, row, prow, helper_rows)
            if metrics['area_ratio'] + 1e-6 < min_ratio:
                return False
            if max_free_length_pct > 0 and metrics['free_length_mm'] > safe_number(row.get('Länge_mm')) * max_free_length_pct / 100.0 + 1e-6:
                return False
            if max_free_side_pct > 0 and metrics['free_side_mm'] > safe_number(row.get('Breite_mm')) * max_free_side_pct / 100.0 + 1e-6:
                return False
            before = original_support.get(str(row.get('Einheit_ID', row.name)))
            if before is not None:
                if metrics['area_ratio'] + 1e-6 < before['area_ratio']:
                    return False
                if metrics['free_length_mm'] > before['free_length_mm'] + 1e-6:
                    return False
                if metrics['free_side_mm'] > before['free_side_mm'] + 1e-6:
                    return False

        relations = blocking_relations(real)
        if not relations.issubset(original_relations):
            return False
        if 'Logische_Reihenfolge_im_Block' in real.columns:
            ranks = dict(zip(
                real['Einheit_ID'].astype(str),
                pd.to_numeric(real['Logische_Reihenfolge_im_Block'], errors='coerce'),
            ))
            for upper_id, lower_id in relations:
                upper_rank, lower_rank = ranks.get(upper_id), ranks.get(lower_id)
                if pd.notna(upper_rank) and pd.notna(lower_rank) and float(upper_rank) > float(lower_rank):
                    return False

        new_cog = _load_center_of_gravity_values_for_platform(candidate, prow)
        for key in ('Schwerpunkt_Abstand_X_mm', 'Schwerpunkt_Abstand_Y_mm'):
            if abs(safe_number(new_cog.get(key))) > abs(safe_number(original_cog.get(key))) + 1.0:
                return False
        return True

    for pname, prow in p_lookup.items():
        budget = compaction_budget()
        if budget.expired(pname):
            continue
        initial = real_rows(result, pname)
        if len(initial) < 2:
            continue
        supported_parent_ids = set()
        if 'Auflager_fuer' in result.columns:
            supported_parent_ids = set(
                result.loc[
                    result['Pritsche'].astype(str).eq(pname)
                    & result.get('Typ', pd.Series(index=result.index, dtype=str)).astype(str).isin(helper_types),
                    'Auflager_fuer',
                ].dropna().astype(str)
            )
        base_z = safe_number(prow.get('Kantholz_erste_Lage_mm'), 0.0)
        candidate_checks = 0

        move_limit = min(max(1, int(max_moves_per_platform)), max(1, len(initial)))
        for _ in range(move_limit):
            if budget.expired(pname):
                break
            real = real_rows(result, pname)
            current_helpers = result[
                result['Pritsche'].astype(str).eq(pname)
                & result.get('Typ', pd.Series(index=result.index, dtype=str)).astype(str).isin(helper_types)
                & result['X_mm'].notna() & result['Y_mm'].notna() & result['Z_mm'].notna()
            ]
            current_relations = blocking_relations(real)
            current_cog = _load_center_of_gravity_values_for_platform(result, prow)
            current_support = {
                str(row.get('Einheit_ID', idx)): support_metrics(real, row, prow, current_helpers)
                for idx, row in real.iterrows()
            }
            current_top = float((real['Z_mm'] + real['Höhe_mm']).max())
            current_z_sum = float(real['Z_mm'].sum())
            best = None
            for idx, row in real.sort_values('Z_mm', ascending=False, kind='stable').iterrows():
                if budget.expired(pname):
                    break
                if bundles_only and str(row.get('Typ', '')).strip() != 'Bund':
                    continue
                if str(row.get('Einheit_ID', idx)) in supported_parent_ids:
                    continue
                old_x, old_y, old_z = (
                    safe_number(row.get('X_mm')), safe_number(row.get('Y_mm')), safe_number(row.get('Z_mm'))
                )
                if old_z <= base_z + 1.0:
                    continue
                length, width = safe_number(row.get('Länge_mm')), safe_number(row.get('Breite_mm'))
                other = real.drop(index=idx)
                all_target_zs = {base_z}
                all_target_zs.update(
                    safe_number(lower.get('Z_mm')) + safe_number(lower.get('Höhe_mm'))
                    for _, lower in other.iterrows()
                    if safe_number(lower.get('Z_mm')) + safe_number(lower.get('Höhe_mm')) < old_z - 1.0
                )
                # Benachbarte tiefere Ebenen zuerst; der Basisboden bleibt immer
                # als Kandidat erhalten. Weitere Kaskadenschritte folgen iterativ.
                adjacent_zs = sorted((z for z in all_target_zs if z > base_z + 1.0), reverse=True)[:3]
                target_zs = {base_z, *adjacent_zs}
                eff_length = safe_number(prow.get('Länge_mm')) + safe_number(prow.get('Überhang_vorne_mm')) + safe_number(prow.get('Überhang_hinten_mm'))
                platform_width = safe_number(prow.get('Breite_mm'))
                x_values = {old_x, 0.0, (eff_length - length) / 2.0, eff_length - length}
                y_values = {old_y, 0.0, (platform_width - width) / 2.0, platform_width - width}
                for _, lower in other.iterrows():
                    lx, ly = safe_number(lower.get('X_mm')), safe_number(lower.get('Y_mm'))
                    x_values.update({lx, lx + safe_number(lower.get('Länge_mm')) + gap_mm, lx - length - gap_mm})
                    y_values.update({ly, ly + safe_number(lower.get('Breite_mm')), ly - width})

                x_values = sorted(
                    (x for x in x_values if -0.1 <= x <= eff_length - length + 0.1),
                    key=lambda x: (abs(x - old_x), abs((x + length / 2.0) - eff_length / 2.0)),
                )[:10]
                y_values = sorted(
                    (y for y in y_values if -0.1 <= y <= platform_width - width + 0.1),
                    key=lambda y: (abs(y - old_y), abs((y + width / 2.0) - platform_width / 2.0)),
                )[:10]
                for z in sorted(target_zs):
                    if budget.expired(pname):
                        break
                    for x in x_values:
                        if budget.expired(pname):
                            break
                        for y in y_values:
                            if budget.expired(pname):
                                break
                            if z >= old_z - 1.0:
                                continue
                            if candidate_checks >= max(1, int(max_candidate_checks_per_platform)):
                                break
                            candidate_checks += 1
                            candidate = result.copy()
                            candidate.loc[idx, ['X_mm', 'Y_mm', 'Z_mm']] = [round(x, 1), round(y, 1), round(z, 1)]
                            if not variant_ok(
                                candidate, pname, prow, current_relations, current_cog, current_support
                            ):
                                continue
                            candidate_real = real_rows(candidate, pname)
                            new_top = float((candidate_real['Z_mm'] + candidate_real['Höhe_mm']).max())
                            new_z_sum = float(candidate_real['Z_mm'].sum())
                            if new_top > current_top + 0.1 or new_z_sum >= current_z_sum - 1.0:
                                continue
                            score = (new_top, new_z_sum, abs(x - old_x) + abs(y - old_y))
                            best = (score, candidate, idx)
                            break
                        if best is not None:
                            break
                        if candidate_checks >= max(1, int(max_candidate_checks_per_platform)):
                            break
                    if best is not None:
                        break
                    if candidate_checks >= max(1, int(max_candidate_checks_per_platform)):
                        break
                if best is not None:
                    break
                if candidate_checks >= max(1, int(max_candidate_checks_per_platform)):
                    break
            if best is None:
                break
            _score, result, moved_idx = best
            if 'Ebene' in result.columns:
                value = str(result.loc[moved_idx, 'Ebene'])
                if 'Lagen kaskadiert verdichtet' not in value:
                    result.loc[moved_idx, 'Ebene'] = f'{value} / Lagen kaskadiert verdichtet'

    return result


@with_compaction_budget
def compact_placements_conservatively(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    max_moves_per_platform: int = 24,
    bundles_only: bool = False,
) -> pd.DataFrame:
    """Verdichtet nur sichere Lagen: keine neue Entlade-Abhängigkeit oder schlechtere Auflage."""
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()
    result = placements_df.copy()
    required = {'Pritsche', 'X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm'}
    if not required.issubset(result.columns):
        return result
    for col in required - {'Pritsche'} | {'Gewicht_kg'}:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')
    atomic_group_column = '_Atomare_Basisgruppe'
    # Group bindings are valid only within this completed postprocess pass.
    # Planning builds candidates incrementally; carrying a provisional binding
    # into the next pass would prevent a newly complete five/six-part block
    # from being evaluated atomically.
    result[atomic_group_column] = ''
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}

    def _real_mask(df: pd.DataFrame, pname: str) -> pd.Series:
        typ = df['Typ'].astype(str) if 'Typ' in df.columns else pd.Series('', index=df.index, dtype=str)
        return (df['Pritsche'].astype(str).eq(pname) & df['X_mm'].notna() & df['Y_mm'].notna()
                & df['Z_mm'].notna() & df['Länge_mm'].notna() & df['Breite_mm'].notna()
                & df['Höhe_mm'].notna()
                & ~typ.isin(helper_types))

    def _xy_overlap(a: pd.Series, b: pd.Series) -> bool:
        return (_axis_overlap_mm(a['X_mm'], a['X_mm'] + a['Länge_mm'], b['X_mm'], b['X_mm'] + b['Länge_mm']) > 0
                and _axis_overlap_mm(a['Y_mm'], a['Y_mm'] + a['Breite_mm'], b['Y_mm'], b['Y_mm'] + b['Breite_mm']) > 0)

    for pname, prow in {str(r.get('Pritsche', '')): r for _, r in platforms_df.iterrows()}.items():
        initial = result.loc[_real_mask(result, pname)].copy()
        if initial.empty:
            continue
        # Die atomare Nachverdichtung ist eine Zusatzoptimierung. Sie darf die
        # Gesamtberechnung nicht minutenlang blockieren. Nach Ablauf bleibt
        # ausschließlich der letzte vollständig validierte Zustand erhalten.
        budget = compaction_budget()
        compaction_deadline = budget.deadline(pname)
        if budget.expired(pname):
            continue
        fixed_parent_ids = set()
        generated_only_parent_ids = set()
        if 'Auflager_fuer' in result.columns and 'Typ' in result.columns:
            bound_supports = result.loc[
                result['Pritsche'].astype(str).eq(pname)
                & result['Typ'].astype(str).isin(helper_types)
                & result['Auflager_fuer'].notna()
            ].copy()
            fixed_parent_ids = set(bound_supports['Auflager_fuer'].astype(str))
            if not bound_supports.empty:
                generated_support = (
                    bound_supports.get('Einheit_ID', pd.Series('', index=bound_supports.index))
                    .astype(str).str.startswith('UBP_')
                    | bound_supports.get('Ebene', pd.Series('', index=bound_supports.index))
                    .astype(str).str.contains('Auflager bei Verladeplanung', na=False)
                )
                generated_only_parent_ids = {
                    str(parent_id)
                    for parent_id, group in bound_supports.assign(_generated=generated_support).groupby(
                        bound_supports['Auflager_fuer'].astype(str), sort=False
                    )
                    if bool(group['_generated'].all())
                }
        base_z = safe_number(prow.get('Kantholz_erste_Lage_mm'), 0.0)
        minimum = max(0.0, min(1.0, safe_number(
            prow.get('Mindest_Stützbreite_%', prow.get('Mindest_Stuetzbreite_%')), 35.0) / 100.0))
        # The original vertical-overlap pairs are the exact established unloading order.
        original_edges = {
            (u, l) for u, upper in initial.iterrows() for l, lower in initial.iterrows() if u != l
            and _xy_overlap(upper, lower) and upper['Z_mm'] >= lower['Z_mm'] + lower['Höhe_mm'] - 1.0
        }
        initial_cog = _load_center_of_gravity_values_for_platform(result, prow)
        accepted_cog_limit = (
            abs(safe_number(initial_cog.get('Schwerpunkt_Abstand_X_mm'), 0.0)),
            abs(safe_number(initial_cog.get('Schwerpunkt_Abstand_Y_mm'), 0.0)),
        )

        def _valid(
            tmp: pd.DataFrame,
            prior_ratios: Dict[Any, float],
            moved_idx: Any,
            baseline_edges: Optional[set] = None,
        ) -> bool:
            if budget.expired(pname):
                return False
            # ``moved_idx`` is normally one index, but an atomic repack passes
            # a complete set.  Every member of that set may legitimately trade
            # its former support for the configured minimum support; all other
            # loads must retain (or improve) their existing support.
            moved_indices = (
                set(moved_idx) if isinstance(moved_idx, (set, list, tuple, pd.Index))
                else {moved_idx}
            )
            current = tmp.loc[_real_mask(tmp, pname)]
            eff_len = safe_number(prow.get('Länge_mm'), 0.0) + safe_number(prow.get('Überhang_vorne_mm'), 0.0) + safe_number(prow.get('Überhang_hinten_mm'), 0.0)
            if ((current['X_mm'] < -0.1).any() or (current['Y_mm'] < -0.1).any()
                    or ((current['X_mm'] + current['Länge_mm']) > eff_len + 0.1).any()
                    or ((current['Y_mm'] + current['Breite_mm']) > safe_number(prow.get('Breite_mm'), 0.0) + 0.1).any()
                    or ((current['Z_mm'] + current['Höhe_mm']) > safe_number(prow.get('Max_Höhe_mm'), 0.0) + 0.1).any()):
                return False
            if not find_geometry_conflicts(current, pd.DataFrame([prow])).empty:
                return False
            # Gebundene Auflager sind keine Ladung und werden von der normalen
            # Kollisionsprüfung bewusst ignoriert. Ihr eigenes Elternelement
            # darf nach einer Verdichtung trotzdem niemals in den Auflagerkörper
            # abgesenkt werden.
            if fixed_parent_ids and 'Einheit_ID' in tmp.columns and 'Auflager_fuer' in tmp.columns:
                real_by_id = {
                    str(row.get('Einheit_ID', '')): row
                    for _, row in current.iterrows()
                }
                supports = tmp[
                    tmp['Pritsche'].astype(str).eq(pname)
                    & tmp.get('Typ', pd.Series('', index=tmp.index)).astype(str).isin(helper_types)
                    & tmp['Auflager_fuer'].notna()
                ]
                for _, support in supports.iterrows():
                    parent = real_by_id.get(str(support.get('Auflager_fuer', '')))
                    if parent is None:
                        continue
                    parent_box = _row_box_values(parent)
                    support_box = _row_box_values(support)
                    if parent_box is not None and support_box is not None and _boxes_overlap_3d(parent_box, support_box, tol=1.0):
                        return False
            current_entries = list(zip(current.index, current.to_dict('records')))
            edges = {
                (u, l) for u, upper in current_entries for l, lower in current_entries if u != l
                and _xy_overlap(upper, lower) and upper['Z_mm'] >= lower['Z_mm'] + lower['Höhe_mm'] - 1.0
            }
            new_edges = edges - (
                original_edges if baseline_edges is None else baseline_edges
            )
            if new_edges:
                # Eine horizontale Neuordnung einer unteren Lage darf unter
                # bereits darüberliegenden Teilen neue reale Tragflächen
                # erzeugen, sofern dadurch die vorgegebene Entladereihenfolge
                # nicht umgedreht wird. Pauschal alle neuen Überdeckungen zu
                # verbieten blockierte im realen F02 die Gruppe 43--48 unter
                # den langen Teilen 31--42.
                if 'Logische_Reihenfolge_im_Block' not in current.columns:
                    return False
                for upper_idx, lower_idx in new_edges:
                    # A terminal-profile cascade moves its dependent upper
                    # layers in the same transaction.  New support within
                    # that transaction is safe only when the established
                    # logical unloading order still runs from upper to lower.
                    if upper_idx not in moved_indices and lower_idx not in moved_indices:
                        return False
                    upper_rank = pd.to_numeric(
                        pd.Series([current.loc[upper_idx, 'Logische_Reihenfolge_im_Block']]),
                        errors='coerce',
                    ).iloc[0]
                    lower_rank = pd.to_numeric(
                        pd.Series([current.loc[lower_idx, 'Logische_Reihenfolge_im_Block']]),
                        errors='coerce',
                    ).iloc[0]
                    if pd.isna(upper_rank) or pd.isna(lower_rank) or float(upper_rank) >= float(lower_rank):
                        return False
            state = init_platform_state(prow, base_z, safe_number(prow.get('Einlage_zwischen_Lagen_mm'), 0.0), 0.0)
            state['placements'] = tmp[tmp['Pritsche'].astype(str).eq(pname)].to_dict('records')
            for idx, row in current.iterrows():
                ratio = _support_area_ratio_for_candidate(state, row['X_mm'], row['Y_mm'], row['Z_mm'], row['Länge_mm'], row['Breite_mm'])
                # Die verschobene Einheit darf von einer vollflächigen oberen
                # Tragfläche auf die Pritsche abgesenkt werden, sofern die
                # konfigurierte Mindestauflage weiterhin erfüllt ist. Bereits
                # liegende Einheiten dürfen durch den Zug dagegen keine Auflage
                # verlieren.
                required_ratio = minimum if idx in moved_indices else max(minimum, prior_ratios.get(idx, 0.0))
                if ratio + 1e-6 < required_ratio:
                    return False
            return True

        def _atomic_shelf_layouts(
            group: pd.DataFrame,
            eff_len: float,
            platform_width: float,
            target_center_x: float,
            anchor_rows: Optional[pd.DataFrame] = None,
        ) -> List[Dict[Any, Tuple[float, float]]]:
            """Return order-preserving one/two-row shelf layouts for ``group``.

            A shelf consumes the greatest width of one of its parts, rather
            than the sum of their widths: parts on that shelf are placed
            longitudinally one after another.  Enumerating the row assignment
            (with the first part fixed in row zero) is small for the bounded
            group size and, unlike greedy row filling, handles a narrow part
            completing an otherwise full second shelf.
            """
            ordered = list(group.iterrows())
            if not ordered:
                return []
            layouts: List[Dict[Any, Tuple[float, float]]] = []
            seen_layout_signatures = set()
            anchors = anchor_rows if anchor_rows is not None else group
            target_z_guess = float(group['Z_mm'].min())
            # The first part is fixed to remove the row-zero/row-one mirror.
            for mask in range(1 << max(0, len(ordered) - 1)):
                if budget.expired(pname):
                    break
                shelves = [[], []]
                shelves[0].append(ordered[0])
                for pos, item in enumerate(ordered[1:]):
                    shelves[(mask >> pos) & 1].append(item)
                shelf_widths = [
                    max((safe_number(row.get('Breite_mm')) for _, row in shelf), default=0.0)
                    for shelf in shelves
                ]
                if sum(shelf_widths) > platform_width + 0.1:
                    continue
                shelf_lengths = [
                    sum(safe_number(row.get('Länge_mm')) for _, row in shelf)
                    for shelf in shelves
                ]
                span = max(shelf_lengths)
                if span > eff_len + 0.1:
                    continue
                # Jede Reihe darf unabhängig an vorhandenen Tragkanten
                # ausgerichtet werden. Bei unterschiedlich langen Reihen ist
                # ein gemeinsamer X-Start unnötig restriktiv und kann die
                # Auflage eines darüberliegenden Teils verkleinern.
                shelf_start_options: List[List[float]] = []
                for shelf_no, shelf_len in enumerate(shelf_lengths):
                    if not shelves[shelf_no]:
                        shelf_start_options.append([0.0])
                        continue
                    max_start = max(0.0, eff_len - shelf_len)
                    base_candidates = {
                        0.0,
                        max_start,
                        target_center_x - shelf_len / 2.0,
                    }
                    candidates = set(base_candidates)
                    support_edge_candidates = set()
                    for _, row in anchors.iterrows():
                        row_x0 = safe_number(row.get('X_mm'), 0.0)
                        row_x1 = row_x0 + safe_number(row.get('Länge_mm'), 0.0)
                        candidates.update([row_x0, row_x1 - shelf_len])
                        if any(
                            abs(
                                safe_number(row.get('Z_mm'))
                                - (
                                    target_z_guess
                                    + safe_number(shelf_row.get('Höhe_mm'))
                                )
                            ) <= 1.0
                            for _, shelf_row in shelves[shelf_no]
                        ):
                            support_edge_candidates.update([row_x0, row_x1 - shelf_len])
                    normalized = {
                        round(max(0.0, min(max_start, value)), 1)
                        for value in candidates
                    }
                    normalized_base = {
                        round(max(0.0, min(max_start, value)), 1)
                        for value in base_candidates | support_edge_candidates
                    }
                    # Das kartesische Produkt zweier Reihen darf nicht mit
                    # jeder Kante des gesamten Stapels explodieren. Mitte und
                    # Grenzen bleiben immer erhalten; ergänzt werden die
                    # nächstliegenden realen Tragkanten.
                    center_start = round(
                        max(0.0, min(max_start, target_center_x - shelf_len / 2.0)),
                        1,
                    )
                    nearest = sorted(
                        normalized - normalized_base,
                        key=lambda value: (abs(value - center_start), value),
                    )
                    shelf_start_options.append(sorted(
                        normalized_base | set(nearest[:max(0, 10 - len(normalized_base))])
                    ))
                for shelf_starts in itertools.product(*shelf_start_options):
                    if budget.expired(pname):
                        break
                    shelf_orders = [(0, 1)]
                    if shelves[0] and shelves[1]:
                        # Links/rechts ist bei asymmetrischer Gesamtladung
                        # keine bedeutungslose Spiegelung: beide Varianten
                        # können unterschiedliche Schwerpunktwerte ergeben.
                        shelf_orders.append((1, 0))
                    for shelf_order in shelf_orders:
                        layout: Dict[Any, Tuple[float, float]] = {}
                        # Zwei 1200-mm-Reihen liegen auf einer 2450-mm-Pritsche
                        # mit je 25 mm Rand. Ein Start bei Y=0 verschlechterte die
                        # bestehende Auflage langer oberer Teile minimal und ließ
                        # die strenge Tragflächenprüfung den ganzen Kaskadenzug
                        # verwerfen.
                        y0 = max(0.0, (platform_width - sum(shelf_widths)) / 2.0)
                        for shelf_no in shelf_order:
                            cursor = shelf_starts[shelf_no]
                            for idx, row in shelves[shelf_no]:
                                layout[idx] = (round(cursor, 1), round(y0, 1))
                                cursor += safe_number(row.get('Länge_mm'))
                            y0 += shelf_widths[shelf_no]
                        signature = tuple(
                            (str(idx), layout[idx][0], layout[idx][1])
                            for idx in sorted(layout, key=lambda value: str(value))
                        )
                        if signature not in seen_layout_signatures:
                            seen_layout_signatures.add(signature)
                            layouts.append(layout)
            group_specs = {
                idx: {
                    'x': safe_number(row.get('X_mm')),
                    'y': safe_number(row.get('Y_mm')),
                    'length': safe_number(row.get('Länge_mm')),
                    'width': safe_number(row.get('Breite_mm')),
                    'height': safe_number(row.get('Höhe_mm')),
                    'weight': max(
                        safe_number(row.get('Gewicht_kg'), 0.0),
                        safe_number(row.get('Länge_mm'))
                        * safe_number(row.get('Breite_mm')),
                    ),
                }
                for idx, row in group.iterrows()
            }
            total_weight = sum(spec['weight'] for spec in group_specs.values()) or 1.0
            old_y_center = sum(
                spec['weight'] * (spec['y'] + spec['width'] / 2.0)
                for spec in group_specs.values()
            ) / total_weight
            anchor_specs = [
                (
                    safe_number(anchor.get('X_mm')),
                    safe_number(anchor.get('Y_mm')),
                    safe_number(anchor.get('X_mm')) + safe_number(anchor.get('Länge_mm')),
                    safe_number(anchor.get('Y_mm')) + safe_number(anchor.get('Breite_mm')),
                    safe_number(anchor.get('Z_mm')),
                )
                for anchor_idx, anchor in anchors.iterrows()
                if anchor_idx not in group_specs
            ]

            def _layout_priority(layout: Dict[Any, Tuple[float, float]]) -> Tuple[float, float, float, float]:
                x0 = min(x for x, _ in layout.values())
                x1 = max(
                    x + group_specs[idx]['length']
                    for idx, (x, _) in layout.items()
                )
                new_y_center = sum(
                    group_specs[idx]['weight'] * (
                        y + group_specs[idx]['width'] / 2.0
                    )
                    for idx, (_, y) in layout.items()
                ) / total_weight
                anchor_overlap = 0.0
                for ax0, ay0, ax1, ay1, anchor_z in anchor_specs:
                    for idx, (x, y) in layout.items():
                        if abs(
                            anchor_z
                            - (target_z_guess + group_specs[idx]['height'])
                        ) > 1.0:
                            continue
                        anchor_overlap += max(
                            0.0,
                            min(ax1, x + group_specs[idx]['length']) - max(ax0, x),
                        ) * max(
                            0.0,
                            min(ay1, y + group_specs[idx]['width']) - max(ay0, y),
                        )
                displacement = sum(
                    abs(x - group_specs[idx]['x'])
                    + abs(y - group_specs[idx]['y'])
                    for idx, (x, y) in layout.items()
                )
                return (
                    x1 - x0,
                    abs(((x0 + x1) / 2.0) - target_center_x),
                    abs(new_y_center - old_y_center),
                    -anchor_overlap,
                    displacement,
                )

            # Vor der teuren vollständigen Tragkettenvalidierung redundante
            # Kantenkombinationen begrenzen. Kompakte, bewegungsarme Varianten
            # bleiben bevorzugt erhalten.
            return sorted(layouts, key=_layout_priority)[:64]

        def _terminal_profile_six_group(movable: pd.DataFrame) -> pd.DataFrame:
            """Return a complete homogeneous terminal six-unit block.

            The last six units of a logical loading block may form a physical
            3x2 shelf. Looking for that structural pattern instead of concrete
            part numbers keeps the compaction usable for other projects.
            """
            if movable.empty or 'Logische_Reihenfolge_im_Block' not in movable.columns:
                return pd.DataFrame()
            ranked = movable.copy()
            ranked['_terminal_rank'] = pd.to_numeric(
                ranked['Logische_Reihenfolge_im_Block'], errors='coerce'
            )
            ranked = ranked[ranked['_terminal_rank'].notna()].sort_values(
                '_terminal_rank', kind='stable'
            )
            if len(ranked) < 6:
                return pd.DataFrame()
            group = ranked.tail(6).drop(columns=['_terminal_rank'])
            heights = pd.to_numeric(group.get('Höhe_mm'), errors='coerce')
            if heights.isna().any() or heights.max() - heights.min() > 1.0:
                return pd.DataFrame()
            if 'Profil' in group.columns and group['Profil'].astype(str).nunique(dropna=False) != 1:
                return pd.DataFrame()
            return group

        # A one-at-a-time move cannot release the interlocking parts of two
        # neighbouring layers.  Before greedy compaction, try a bounded atomic
        # move: select compatible nearby upper-layer loads, pack them as up to
        # two variable-width shelves on one lower Z, and validate the *whole*
        # resulting state.  Nothing about the units themselves (including
        # order/rank, rotation, trips, or platform limits) is changed.
        for _atomic_attempt in range(min(2, max(1, max_moves_per_platform))):
            if time.monotonic() >= compaction_deadline:
                break
            current = result.loc[_real_mask(result, pname)].copy()
            if len(current) < 2:
                break
            state = init_platform_state(prow, base_z, safe_number(prow.get('Einlage_zwischen_Lagen_mm'), 0.0), 0.0)
            state['placements'] = result[result['Pritsche'].astype(str).eq(pname)].to_dict('records')
            ratios = {
                idx: _support_area_ratio_for_candidate(
                    state, row['X_mm'], row['Y_mm'], row['Z_mm'], row['Länge_mm'], row['Breite_mm']
                )
                for idx, row in current.iterrows()
            }
            side_pair_baseline_edges = {
                (u, l)
                for u, upper in current.iterrows()
                for l, lower in current.iterrows()
                if u != l
                and _xy_overlap(upper, lower)
                and upper['Z_mm'] >= lower['Z_mm'] + lower['Höhe_mm'] - 1.0
            }
            eff_len = (
                safe_number(prow.get('Länge_mm'), 0.0)
                + safe_number(prow.get('Überhang_vorne_mm'), 0.0)
                + safe_number(prow.get('Überhang_hinten_mm'), 0.0)
            )
            platform_center_x = (
                safe_number(prow.get('Überhang_hinten_mm'), 0.0)
                + safe_number(prow.get('Länge_mm'), 0.0) / 2.0
            )
            platform_width = safe_number(prow.get('Breite_mm'), 0.0)
            target_zs = {base_z}
            target_zs.update(
                safe_number(row['Z_mm']) + safe_number(row['Höhe_mm'])
                for _, row in current.iterrows()
            )
            atomic_best = None
            current_z_sum = float(current['Z_mm'].sum())
            current_top = float((current['Z_mm'] + current['Höhe_mm']).max())
            for target_z in sorted(target_zs):
                if time.monotonic() >= compaction_deadline:
                    break
                movable = current
                if bundles_only:
                    # Im Bundmodus ist der Bund die atomare Verladeeinheit.
                    # Einzelteile dürfen weder in einen Bundzug geraten noch
                    # als dessen unvollständiger Rest verschoben werden.
                    movable = movable[movable.get('Typ', pd.Series('', index=movable.index)).astype(str).eq('Bund')]
                movable = movable[
                    movable.get(
                        atomic_group_column,
                        pd.Series('', index=movable.index),
                    ).astype(str).str.strip().eq('')
                ]
                if fixed_parent_ids and 'Einheit_ID' in movable.columns:
                    # Ein gebundenes Auflager verbietet das Absenken seines
                    # Elternelements, nicht aber eine horizontale Neuordnung
                    # auf derselben Höhe. Das ist für die reale F02-Gruppe
                    # entscheidend: 47/48 bilden bereits die unterste Lage und
                    # ihre Auflager können in X/Y sicher mitgeführt werden.
                    supported_parent = movable['Einheit_ID'].astype(str).isin(fixed_parent_ids)
                    generated_only_parent = movable['Einheit_ID'].astype(str).isin(generated_only_parent_ids)
                    already_on_target = (movable['Z_mm'] - target_z).abs() <= 1.0
                    movable = movable[~supported_parent | already_on_target | generated_only_parent]
                # Repack the parts already on the target height together with
                # the adjacent upper levels.  Excluding these target-level
                # parts was precisely what prevented the F02 43--48 group
                # from releasing enough lateral space for its final 3x2
                # arrangement.
                on_target = movable[(movable['Z_mm'] - target_z).abs() <= 1.0]
                above = movable[movable['Z_mm'] > target_z + 1.0]
                # Auch ein einziges verbliebenes oberes Teil muss gemeinsam
                # mit der bereits verdichteten Ziellage neu gepackt werden.
                # Im realen F02 blieben nach der ersten Stufe nur 43 oben und
                # 44--47 unten; die frühere Mindestzahl 2 übersprang genau
                # diesen letzten Kaskadenschritt.
                if len(above) < 1:
                    continue
                # Only the first two occupied levels above the target are
                # considered adjacent.  This bounds the search and avoids
                # pulling a remote stack through an intervening layer.
                source_zs = sorted(above['Z_mm'].round(1).unique())[:2]
                pool = pd.concat([
                    on_target,
                    above[above['Z_mm'].round(1).isin(source_zs)],
                ]).sort_values(
                    ['Logische_Reihenfolge_im_Block', 'Z_mm']
                    if 'Logische_Reihenfolge_im_Block' in current.columns else ['Z_mm'],
                    kind='stable',
                )
                if len(pool) < 2:
                    continue
                pool = pool.head(8)  # 2^7 row assignments remain inexpensive.
                group_sets: List[Tuple[Any, ...]] = []
                terminal_group = _terminal_profile_six_group(movable)
                if (
                    not terminal_group.empty
                    and (terminal_group['Z_mm'] >= target_z - 1.0).all()
                    and (terminal_group['Z_mm'] > target_z + 1.0).any()
                ):
                    # Evaluate the complete, homogeneous terminal block before
                    # generic subsets.  Thus 43--48 (and F01 21--26) remain an
                    # actual six-unit 3x2 candidate, never a partial bundle.
                    group_sets.append(tuple(terminal_group.index))
                pool_indices = list(pool.index)
                # Den typischen letzten Kaskadenschritt zuerst prüfen:
                # bestehende Ziellage plus genau ein Teil der nächsthöheren
                # Lage. Spätere logische Teile zuerst, damit bei F02 Teil 43
                # vor dem wesentlich längeren Teil 42 geprüft wird.
                on_target_indices = list(on_target.index.intersection(pool.index))
                nearest_above = above[
                    (above['Z_mm'] - above['Z_mm'].min()).abs() <= 1.0
                ]
                if 'Logische_Reihenfolge_im_Block' in nearest_above.columns:
                    nearest_above = nearest_above.sort_values(
                        'Logische_Reihenfolge_im_Block', ascending=False, kind='stable'
                    )
                for upper_idx in nearest_above.index:
                    if upper_idx in pool.index:
                        group_sets.append(tuple(on_target_indices + [upper_idx]))
                # Full adjacent layers are the useful normal case (e.g. 3x2).
                group_sets.append(tuple(pool_indices))
                # When the complete local pool cannot fit, use bounded true
                # subsets (not merely contiguous dataframe rows).  This
                # allows an unrelated part to stay where it is while retaining
                # exhaustive validation for the selected atomic group.
                for size in range(min(6, len(pool_indices)), 1, -1):
                    for group_indices in itertools.combinations(pool_indices, size):
                        group_sets.append(group_indices)
                        if len(group_sets) >= 12:
                            break
                    if len(group_sets) >= 12:
                        break
                seen_groups = set()
                for group_indices in group_sets:
                    if time.monotonic() >= compaction_deadline:
                        break
                    if group_indices in seen_groups:
                        continue
                    seen_groups.add(group_indices)
                    group = current.loc[list(group_indices)]
                    is_terminal_profile_group = (
                        not terminal_group.empty
                        and set(group_indices) == set(terminal_group.index)
                    )
                    if 'Logische_Reihenfolge_im_Block' in group.columns:
                        group = group.sort_values(
                            ['Logische_Reihenfolge_im_Block', 'Z_mm'],
                            kind='stable',
                        )
                    if not (group['Z_mm'] >= target_z - 1.0).all() or not (group['Z_mm'] > target_z + 1.0).any():
                        continue
                    for layout in _atomic_shelf_layouts(group, eff_len, platform_width, platform_center_x, current):
                        if budget.expired(pname):
                            break
                        candidate = result.copy()
                        for idx, (x, y) in layout.items():
                            candidate.loc[idx, ['X_mm', 'Y_mm', 'Z_mm']] = [x, y, round(target_z, 1)]
                        moved_indices = set(group_indices)
                        if is_terminal_profile_group:
                            # The terminal 43--48 / 21--26 profile shelf is a
                            # real 3x2 base.  Its former staggered positions
                            # can carry upper rows only provisionally.  Settle
                            # every *dependent* upper row in the same atomic
                            # candidate, so the complete stack is validated as
                            # a cascade rather than rejecting 43/44 in
                            # isolation because their old upper loads remain.
                            dependents = set()
                            frontier = set(group_indices)
                            while frontier:
                                next_frontier = set()
                                for lower_idx in frontier:
                                    lower = current.loc[lower_idx]
                                    for upper_idx, upper in current.iterrows():
                                        if upper_idx in moved_indices or upper_idx in dependents:
                                            continue
                                        if (
                                            safe_number(upper.get('Z_mm'))
                                            >= safe_number(lower.get('Z_mm')) + safe_number(lower.get('Höhe_mm')) - 1.0
                                            and _xy_overlap(upper, lower)
                                        ):
                                            dependents.add(upper_idx)
                                            next_frontier.add(upper_idx)
                                frontier = next_frontier
                            # Bottom-up settling permits a dependent layer to
                            # become the verified support of the next layer.
                            # X/Y are deliberately unchanged: only genuine
                            # vertical dependencies participate in this
                            # cascade; unrelated rows remain byte-for-byte at
                            # their original position.
                            for upper_idx in sorted(
                                dependents,
                                key=lambda value: safe_number(current.loc[value].get('Z_mm')),
                            ):
                                upper = candidate.loc[upper_idx]
                                old_z = safe_number(current.loc[upper_idx].get('Z_mm'))
                                lower_tops = []
                                for lower_idx, lower in candidate.loc[
                                    _real_mask(candidate, pname)
                                ].iterrows():
                                    if lower_idx == upper_idx:
                                        continue
                                    original_lower_z = safe_number(current.loc[lower_idx].get('Z_mm'))
                                    if original_lower_z >= old_z - 1.0 or not _xy_overlap(upper, lower):
                                        continue
                                    lower_top = safe_number(lower.get('Z_mm')) + safe_number(lower.get('Höhe_mm'))
                                    if lower_top <= old_z + 1.0:
                                        lower_tops.append(lower_top)
                                if lower_tops:
                                    candidate.loc[upper_idx, 'Z_mm'] = round(max(lower_tops), 1)
                                    moved_indices.add(upper_idx)
                        # Automatisch erzeugte Auflager gehören zur alten
                        # Position. Wird ihr Elternelement wirklich abgesenkt,
                        # werden sie entfernt und die neue Lage anschließend
                        # über die normale Mindestauflage-/Tragkettenprüfung
                        # validiert. Manuelle Auflager werden nie entfernt.
                        moved_parent_ids = {
                            str(result.loc[idx].get('Einheit_ID', ''))
                            for idx in group_indices
                            if safe_number(result.loc[idx].get('Z_mm'), target_z) > target_z + 1.0
                            and str(result.loc[idx].get('Einheit_ID', '')) in generated_only_parent_ids
                        }
                        if moved_parent_ids and 'Auflager_fuer' in candidate.columns:
                            generated_support = (
                                candidate.get('Einheit_ID', pd.Series('', index=candidate.index))
                                .astype(str).str.startswith('UBP_')
                                | candidate.get('Ebene', pd.Series('', index=candidate.index))
                                .astype(str).str.contains('Auflager bei Verladeplanung', na=False)
                            )
                            candidate = candidate.loc[
                                ~(
                                    candidate['Auflager_fuer'].astype(str).isin(moved_parent_ids)
                                    & generated_support
                                )
                            ].copy()
                        candidate = _sync_planned_support_rows_to_load(candidate)
                        if not _valid(candidate, ratios, moved_indices):
                            continue
                        candidate_current = candidate.loc[_real_mask(candidate, pname)]
                        new_top = float((candidate_current['Z_mm'] + candidate_current['Höhe_mm']).max())
                        new_z_sum = float(candidate_current['Z_mm'].sum())
                        if new_top > current_top + 0.1 or new_z_sum >= current_z_sum - 1.0:
                            continue
                        new_cog = _load_center_of_gravity_values_for_platform(candidate, prow)
                        if (abs(safe_number(new_cog.get('Schwerpunkt_Abstand_X_mm'), 0.0)) > accepted_cog_limit[0] + 1.0
                                or abs(safe_number(new_cog.get('Schwerpunkt_Abstand_Y_mm'), 0.0)) > accepted_cog_limit[1] + 1.0):
                            continue
                        candidate_group = candidate.loc[list(moved_indices)]
                        group_x_span = float(
                            (candidate_group['X_mm'] + candidate_group['Länge_mm']).max()
                            - candidate_group['X_mm'].min()
                        )
                        # Bei gleicher Höhenverbesserung echte 2D-Belegung
                        # bevorzugen: zwei seitliche Reihen mit kürzerer
                        # Längsausdehnung statt alle Teile hintereinander.
                        score = (new_top, new_z_sum, group_x_span, len(moved_indices))
                        if atomic_best is None or score < atomic_best[0]:
                            atomic_best = (
                                score,
                                candidate,
                                moved_indices,
                                set(group_indices),
                                is_terminal_profile_group,
                            )
                            # Jede harte Geometrie-, Tragketten-, Auflage-,
                            # Reihenfolge- und Schwerpunktprüfung ist erfüllt.
                            # Weitere tausende Layoutvarianten ändern die
                            # Sicherheit nicht und verzögern nur die Planung.
                            break
                    if atomic_best is not None:
                        break
                if atomic_best is not None:
                    break
            if atomic_best is None:
                break
            _, result, moved_group, atomic_core_group, is_terminal_atomic_group = atomic_best
            atomic_group_id = (
                f"{pname}:{'terminal' if is_terminal_atomic_group else 'atomic'}:"
                + ','.join(sorted(
                    str(result.loc[idx].get('Einheit_ID', idx))
                    for idx in atomic_core_group
                ))
            )
            result.loc[list(atomic_core_group), atomic_group_column] = atomic_group_id
            if 'Ebene' in result.columns:
                for moved in moved_group:
                    value = str(result.loc[moved, 'Ebene'])
                    if 'atomar verdichtet' not in value:
                        result.loc[moved, 'Ebene'] = f'{value} / atomar verdichtet'

        # Vier aufeinanderfolgende, gleich hohe Einheiten können eine sichere
        # Bounded local multi-layer recombination replaces the former
        # shape-specific cross-layer and single-side-strip stages.  It uses
        # only logical rank and geometry: five consecutive equal-height units
        # are partitioned into a lower lateral three-pack and an upper lateral
        # two-pack, then their dependent chain is settled atomically.
        current = result.loc[_real_mask(result, pname)].copy()
        if (not budget.expired(pname)
                and 'Logische_Reihenfolge_im_Block' in current.columns and len(current) >= 5):
            current_top = float((current['Z_mm'] + current['Höhe_mm']).max())
            current_z_sum = float(current['Z_mm'].sum())
            ranked = current.assign(_rank=pd.to_numeric(
                current['Logische_Reihenfolge_im_Block'], errors='coerce'
            )).dropna(subset=['_rank']).sort_values('_rank', kind='stable')
            state = init_platform_state(prow, base_z, safe_number(
                prow.get('Einlage_zwischen_Lagen_mm'), 0.0
            ), 0.0)
            state['placements'] = result[result['Pritsche'].astype(str).eq(pname)].to_dict('records')
            ratios = {idx: _support_area_ratio_for_candidate(
                state, row['X_mm'], row['Y_mm'], row['Z_mm'], row['Länge_mm'], row['Breite_mm']
            ) for idx, row in current.iterrows()}
            local_best = None
            ranked_indices = list(ranked.index)
            for pos in range(len(ranked_indices) - 4):
                if budget.expired(pname):
                    break
                window_indices = ranked_indices[pos:pos + 5]
                window = current.loc[window_indices]
                window_index_set = set(window_indices)
                intersected_group_ids = {
                    str(value).strip()
                    for value in window.get(
                        atomic_group_column,
                        pd.Series('', index=window.index),
                    ).tolist()
                    if str(value).strip()
                }
                # A complete five-unit window supersedes provisional broad
                # shelf groups, even if those groups also contain an outside
                # dependent. Only the accepted terminal 3x2 base is immutable.
                if any(
                    ':terminal:' in group_id
                    and not set(current.index[
                        current[atomic_group_column].astype(str).eq(group_id)
                    ]).issubset(window_index_set)
                    for group_id in intersected_group_ids
                ):
                    continue
                ranks = pd.to_numeric(window['Logische_Reihenfolge_im_Block'], errors='coerce').tolist()
                heights = pd.to_numeric(window['Höhe_mm'], errors='coerce')
                if (any(abs(ranks[i + 1] - ranks[i] - 1.0) > 0.1 for i in range(4))
                        or heights.isna().any() or heights.max() - heights.min() > 1.0):
                    continue
                height = float(heights.iloc[0])
                target_z = float(window['Z_mm'].min())
                if target_z < base_z - 0.1:
                    continue
                narrowest_indices = tuple(sorted(
                    window_indices,
                    key=lambda idx: safe_number(current.loc[idx].get('Breite_mm')),
                )[:2])
                # Die transitive Abhängigkeit hängt vom ursprünglichen lokalen
                # Fenster ab, nicht von einer einzelnen Layoutvariante.
                window_dependents = set()
                frontier = set(window_indices)
                while frontier:
                    next_frontier = set()
                    for lower_idx in frontier:
                        lower = current.loc[lower_idx]
                        for upper_idx, upper in current.iterrows():
                            if upper_idx in window_indices or upper_idx in window_dependents:
                                continue
                            if (
                                safe_number(upper.get('Z_mm'))
                                >= safe_number(lower.get('Z_mm'))
                                + safe_number(lower.get('Höhe_mm')) - 1.0
                                and _xy_overlap(upper, lower)
                            ):
                                window_dependents.add(upper_idx)
                                next_frontier.add(upper_idx)
                    frontier = next_frontier
                for lower_indices in itertools.combinations(window_indices, 3):
                    upper_indices = tuple(idx for idx in window_indices if idx not in lower_indices)
                    if (sum(safe_number(current.loc[idx].get('Breite_mm')) for idx in lower_indices) > platform_width + 0.1
                            or sum(safe_number(current.loc[idx].get('Breite_mm')) for idx in upper_indices) > platform_width + 0.1):
                        continue
                    # Querreihen folgen der logischen Reihenfolge oder ihrer
                    # vollständigen Spiegelung. Weitere Permutationen schaffen
                    # keine zusätzliche Entladereihenfolge, vervielfachen aber
                    # die teure Tragkettenprüfung.
                    lower_sorted = tuple(sorted(
                        lower_indices,
                        key=lambda idx: safe_number(current.loc[idx].get(
                            'Logische_Reihenfolge_im_Block'
                        )),
                    ))
                    lower_orders = list(dict.fromkeys(
                        (lower_sorted, tuple(reversed(lower_sorted)))
                    ))
                    # Width-driven lateral candidates ensure the two narrowest
                    # compatible units are tried directly next to each other,
                    # including both mirrors, rather than leaving a wide unit
                    # between them because of logical rank order.
                    if set(narrowest_indices).issubset(lower_indices):
                        remaining_idx = next(
                            idx for idx in lower_indices if idx not in narrowest_indices
                        )
                        narrow_a, narrow_b = narrowest_indices
                        lower_orders.extend([
                            (narrow_a, narrow_b, remaining_idx),
                            (narrow_b, narrow_a, remaining_idx),
                            (remaining_idx, narrow_a, narrow_b),
                            (remaining_idx, narrow_b, narrow_a),
                        ])
                        lower_orders = list(dict.fromkeys(lower_orders))
                    upper_sorted = tuple(sorted(
                        upper_indices,
                        key=lambda idx: safe_number(current.loc[idx].get(
                            'Logische_Reihenfolge_im_Block'
                        )),
                    ))
                    upper_orders = list(dict.fromkeys(
                        (upper_sorted, tuple(reversed(upper_sorted)))
                    ))
                    for lower_order in lower_orders:
                        lower_y, cursor = {}, (platform_width - sum(
                            safe_number(current.loc[idx].get('Breite_mm')) for idx in lower_order
                        )) / 2.0
                        for idx in lower_order:
                            lower_y[idx] = round(cursor, 1)
                            cursor += safe_number(current.loc[idx].get('Breite_mm'))
                        for upper_order in upper_orders:
                            upper_y, cursor = {}, (platform_width - sum(
                                safe_number(current.loc[idx].get('Breite_mm')) for idx in upper_order
                            )) / 2.0
                            for idx in upper_order:
                                upper_y[idx] = round(cursor, 1)
                                cursor += safe_number(current.loc[idx].get('Breite_mm'))
                            x_options = []
                            for idx in window_indices:
                                row = current.loc[idx]
                                max_x = eff_len - safe_number(row.get('Länge_mm'))
                                if max_x < -0.1:
                                    x_options = []
                                    break
                                values = {safe_number(row.get('X_mm'))}
                                if idx in upper_indices:
                                    values.update({
                                        platform_center_x - safe_number(row.get('Länge_mm')) / 2.0,
                                        max_x,  # furthest safe forward position
                                    })
                                normalized_x = sorted({
                                    round(max(0.0, min(max_x, value)), 1) for value in values
                                }, key=lambda value: (abs(value - safe_number(row.get('X_mm'))), -value))
                                x_options.append(normalized_x)
                            if not x_options:
                                continue
                            for x_values in itertools.product(*x_options):
                                if budget.expired(pname):
                                    break
                                candidate = result.copy()
                                for idx, x in zip(window_indices, x_values):
                                    y = lower_y[idx] if idx in lower_y else upper_y[idx]
                                    z = target_z if idx in lower_y else target_z + height
                                    candidate.loc[idx, ['X_mm', 'Y_mm', 'Z_mm']] = [x, y, round(z, 1)]
                                moved_indices = set(window_indices)
                                # Transitive dependent rows follow their new
                                # supports bottom-up; unrelated rows do not.
                                for upper_idx in sorted(
                                    window_dependents,
                                    key=lambda idx: safe_number(current.loc[idx].get('Z_mm')),
                                ):
                                    old_z = safe_number(current.loc[upper_idx].get('Z_mm'))
                                    upper = candidate.loc[upper_idx]
                                    tops = [
                                        safe_number(lower.get('Z_mm')) + safe_number(lower.get('Höhe_mm'))
                                        for lower_idx, lower in candidate.loc[_real_mask(candidate, pname)].iterrows()
                                        if lower_idx != upper_idx
                                        and safe_number(current.loc[lower_idx].get('Z_mm')) < old_z - 1.0
                                        and _xy_overlap(upper, lower)
                                        and safe_number(lower.get('Z_mm')) + safe_number(lower.get('Höhe_mm')) <= old_z + 1.0
                                    ]
                                    if tops:
                                        candidate.loc[upper_idx, 'Z_mm'] = round(max(tops), 1)
                                        moved_indices.add(upper_idx)
                                if not _valid(candidate, ratios, moved_indices):
                                    continue
                                candidate_current = candidate.loc[_real_mask(candidate, pname)]
                                new_top = float((candidate_current['Z_mm'] + candidate_current['Höhe_mm']).max())
                                new_sum = float(candidate_current['Z_mm'].sum())
                                if new_top > current_top + 0.1 or new_sum >= current_z_sum - 1.0:
                                    continue
                                new_cog = _load_center_of_gravity_values_for_platform(candidate, prow)
                                if (abs(safe_number(new_cog.get('Schwerpunkt_Abstand_X_mm'))) > accepted_cog_limit[0] + 1.0
                                        or abs(safe_number(new_cog.get('Schwerpunkt_Abstand_Y_mm'))) > accepted_cog_limit[1] + 1.0):
                                    continue
                                x0, x1 = float(candidate_current['X_mm'].min()), float((candidate_current['X_mm'] + candidate_current['Länge_mm']).max())
                                overhang = abs(x0 - safe_number(prow.get('Überhang_hinten_mm'))) + abs((eff_len - x1) - safe_number(prow.get('Überhang_vorne_mm')))
                                narrow_adjacent = False
                                if set(narrowest_indices).issubset(lower_indices):
                                    narrow_a, narrow_b = narrowest_indices
                                    narrow_adjacent = (
                                        abs(
                                            lower_y[narrow_a]
                                            + safe_number(current.loc[narrow_a].get('Breite_mm'))
                                            - lower_y[narrow_b]
                                        ) <= 0.1
                                        or abs(
                                            lower_y[narrow_b]
                                            + safe_number(current.loc[narrow_b].get('Breite_mm'))
                                            - lower_y[narrow_a]
                                        ) <= 0.1
                                    )
                                score = (
                                    # Build the lowest logical shelf first.
                                    # Several overlapping five-unit windows can
                                    # all be valid in a long equal-height run;
                                    # preferring the latest rank makes 38--42
                                    # the base shelf before 31--37 is rebuilt
                                    # above it, instead of consuming an earlier
                                    # window and leaving its last member high.
                                    -max(float(rank) for rank in ranks),
                                    new_top,
                                    new_sum,
                                    0 if narrow_adjacent else 1,
                                    abs(safe_number(new_cog.get('Schwerpunkt_Abstand_X_mm')))
                                    + abs(safe_number(new_cog.get('Schwerpunkt_Abstand_Y_mm'))),
                                    overhang,
                                )
                                if local_best is None or score < local_best[0]:
                                    local_best = (
                                        score,
                                        candidate,
                                        moved_indices,
                                        set(window_indices),
                                        set(intersected_group_ids),
                                    )
            if local_best is not None:
                (
                    _,
                    result,
                    moved_indices,
                    atomic_core_group,
                    replaced_group_ids,
                ) = local_best
                provisional_group_ids = {
                    group_id
                    for group_id in replaced_group_ids
                    if ':terminal:' not in group_id
                }
                if provisional_group_ids:
                    result.loc[
                        result[atomic_group_column].astype(str).isin(provisional_group_ids),
                        atomic_group_column,
                    ] = ''
                atomic_group_id = (
                    f'{pname}:local:'
                    + ','.join(sorted(
                        str(result.loc[idx].get('Einheit_ID', idx))
                        for idx in atomic_core_group
                    ))
                )
                result.loc[list(atomic_core_group), atomic_group_column] = atomic_group_id
                if 'Ebene' in result.columns:
                    for moved in moved_indices:
                        value = str(result.loc[moved, 'Ebene'])
                        if 'lokal mehrlagig verdichtet' not in value:
                            result.loc[moved, 'Ebene'] = f'{value} / lokal mehrlagig verdichtet'

        # Legacy shape-specific stages are intentionally disabled: the bounded
        # five-unit search above is the sole cross-layer recombination path.
        # Querlagen-Kaskade bilden: schmal / breit / breit / schmal. Die erste,
        # dritte und vierte Einheit teilen die tiefere Lage; die zweite liegt
        # darüber ausschließlich auf den logisch späteren Einheiten.
        current = result.loc[_real_mask(result, pname)].copy()
        if False and 'Logische_Reihenfolge_im_Block' in current.columns and len(current) >= 4:
            ranked = current.assign(
                _rank=pd.to_numeric(
                    current['Logische_Reihenfolge_im_Block'], errors='coerce'
                )
            ).dropna(subset=['_rank']).sort_values('_rank', kind='stable')
            state = init_platform_state(
                prow, base_z,
                safe_number(prow.get('Einlage_zwischen_Lagen_mm'), 0.0), 0.0,
            )
            state['placements'] = result[
                result['Pritsche'].astype(str).eq(pname)
            ].to_dict('records')
            ratios = {
                idx: _support_area_ratio_for_candidate(
                    state, row['X_mm'], row['Y_mm'], row['Z_mm'],
                    row['Länge_mm'], row['Breite_mm'],
                )
                for idx, row in current.iterrows()
            }
            cross_baseline_edges = {
                (u, l)
                for u, upper in current.iterrows()
                for l, lower in current.iterrows()
                if u != l
                and _xy_overlap(upper, lower)
                and upper['Z_mm'] >= lower['Z_mm'] + lower['Höhe_mm'] - 1.0
            }
            cross_best = None
            ranked_indices = list(ranked.index)
            for pos in range(len(ranked_indices) - 3):
                window_indices = ranked_indices[pos:pos + 4]
                window = current.loc[window_indices]
                ranks = pd.to_numeric(
                    window['Logische_Reihenfolge_im_Block'], errors='coerce'
                ).tolist()
                if any(abs(ranks[i + 1] - ranks[i] - 1.0) > 0.1 for i in range(3)):
                    continue
                heights = pd.to_numeric(window['Höhe_mm'], errors='coerce')
                if heights.isna().any() or heights.max() - heights.min() > 1.0:
                    continue
                first_idx, second_idx, third_idx, fourth_idx = window_indices
                first, second, third, fourth = (
                    current.loc[first_idx], current.loc[second_idx],
                    current.loc[third_idx], current.loc[fourth_idx],
                )
                widths = [
                    safe_number(first.get('Breite_mm')),
                    safe_number(second.get('Breite_mm')),
                    safe_number(third.get('Breite_mm')),
                    safe_number(fourth.get('Breite_mm')),
                ]
                if (
                    widths[0] >= platform_width * 0.5
                    or widths[3] >= platform_width * 0.5
                    or widths[1] < platform_width * 0.4
                    or widths[2] < platform_width * 0.4
                    or widths[0] + widths[2] + widths[3] > platform_width + 0.1
                ):
                    continue
                target_z = safe_number(fourth.get('Z_mm'))
                height = float(heights.iloc[0])
                if target_z < base_z - 0.1 or safe_number(first.get('Z_mm')) <= target_z + 1.0:
                    continue
                for lower_order in (
                    (first_idx, third_idx, fourth_idx),
                    (fourth_idx, third_idx, first_idx),
                ):
                    total_width = sum(safe_number(current.loc[idx].get('Breite_mm')) for idx in lower_order)
                    start_y = (platform_width - total_width) / 2.0
                    y_positions = {}
                    cursor = start_y
                    for idx in lower_order:
                        y_positions[idx] = round(cursor, 1)
                        cursor += safe_number(current.loc[idx].get('Breite_mm'))
                    # Die zweite Einheit darf die logisch frühere erste Einheit
                    # nicht überdecken; sie liegt auf der dritten/vierten.
                    upper_y = y_positions[third_idx]
                    max_second_x = eff_len - safe_number(second.get('Länge_mm'))
                    second_x_candidates = {
                        max(0.0, min(max_second_x, safe_number(second.get('X_mm')))),
                        max(0.0, min(max_second_x, platform_center_x - safe_number(second.get('Länge_mm')) / 2.0)),
                        max(0.0, max_second_x),
                    }
                    for second_x in sorted(second_x_candidates):
                        candidate = result.copy()
                        for idx in lower_order:
                            candidate.loc[idx, ['Y_mm', 'Z_mm']] = [
                                y_positions[idx], round(target_z, 1),
                            ]
                        candidate.loc[second_idx, ['X_mm', 'Y_mm', 'Z_mm']] = [
                            round(second_x, 1), upper_y, round(target_z + height, 1),
                        ]
                        moved_indices = set(window_indices)
                        candidate_state = init_platform_state(
                            prow, base_z,
                            safe_number(prow.get('Einlage_zwischen_Lagen_mm'), 0.0),
                            0.0,
                        )
                        candidate_state['placements'] = candidate[
                            candidate['Pritsche'].astype(str).eq(pname)
                        ].to_dict('records')
                        # Eine direkt auf der neu gebildeten Querlagen-Kaskade
                        # stehende Einheit gehört zur selben atomaren Prüfung.
                        # Sie darf auf die konfigurierte Mindestauflage wechseln,
                        # muss diese aber weiterhin vollständig erreichen.
                        dependent_z = target_z + 2.0 * height
                        for dependent_idx, dependent in current.iterrows():
                            if dependent_idx in moved_indices:
                                continue
                            if abs(safe_number(dependent.get('Z_mm')) - dependent_z) > 1.0:
                                continue
                            new_ratio = _support_area_ratio_for_candidate(
                                candidate_state,
                                candidate.loc[dependent_idx, 'X_mm'],
                                candidate.loc[dependent_idx, 'Y_mm'],
                                candidate.loc[dependent_idx, 'Z_mm'],
                                candidate.loc[dependent_idx, 'Länge_mm'],
                                candidate.loc[dependent_idx, 'Breite_mm'],
                            )
                            if minimum - 1e-6 <= new_ratio < ratios.get(dependent_idx, 0.0) - 1e-6:
                                moved_indices.add(dependent_idx)
                        if not _valid(
                            candidate, ratios, moved_indices,
                            baseline_edges=cross_baseline_edges,
                        ):
                            continue
                        new_cog = _load_center_of_gravity_values_for_platform(candidate, prow)
                        if (
                            abs(safe_number(new_cog.get('Schwerpunkt_Abstand_X_mm')))
                            > accepted_cog_limit[0] + 1.0
                            or abs(safe_number(new_cog.get('Schwerpunkt_Abstand_Y_mm')))
                            > accepted_cog_limit[1] + max(1.0, platform_width * 0.05)
                        ):
                            continue
                        score = (
                            abs(safe_number(new_cog.get('Schwerpunkt_Abstand_X_mm'))),
                            abs(safe_number(new_cog.get('Schwerpunkt_Abstand_Y_mm'))),
                            -second_x,
                        )
                        if cross_best is None or score < cross_best[0]:
                            cross_best = (score, candidate, moved_indices)
            if cross_best is not None:
                _, result, moved_indices = cross_best
                if 'Ebene' in result.columns:
                    for moved in moved_indices:
                        value = str(result.loc[moved, 'Ebene'])
                        if 'Querlagen-Kaskade' not in value:
                            result.loc[moved, 'Ebene'] = f'{value} / Querlagen-Kaskade'

        # Eine schmale Einheit darf nach der vertikalen Kaskade einen freien
        # Seitenstreifen einer tieferen Lage nutzen. Die vorhandene Grundgruppe
        # wird dabei nicht neu gepackt; verschoben wird genau eine vollständige
        # Verladeeinheit.
        for _side_pair_attempt in range(0):
            current = result.loc[_real_mask(result, pname)].copy()
            state = init_platform_state(
                prow, base_z,
                safe_number(prow.get('Einlage_zwischen_Lagen_mm'), 0.0), 0.0,
            )
            state['placements'] = result[
                result['Pritsche'].astype(str).eq(pname)
            ].to_dict('records')
            ratios = {
                idx: _support_area_ratio_for_candidate(
                    state, row['X_mm'], row['Y_mm'], row['Z_mm'],
                    row['Länge_mm'], row['Breite_mm'],
                )
                for idx, row in current.iterrows()
            }
            pair_best = None
            for upper_idx, upper in current.sort_values(
                ['Breite_mm', 'Z_mm'], kind='stable'
            ).iterrows():
                if bundles_only and str(upper.get('Typ', '')).strip() != 'Bund':
                    continue
                if str(upper.get('Einheit_ID', '')) in fixed_parent_ids:
                    continue
                old_z = safe_number(upper.get('Z_mm'))
                width = safe_number(upper.get('Breite_mm'))
                length = safe_number(upper.get('Länge_mm'))
                max_x = eff_len - length
                if width <= 0.0 or length <= 0.0 or max_x < -0.1:
                    continue
                lower_levels = sorted(
                    z for z in current['Z_mm'].round(1).unique()
                    if base_z - 0.1 <= z < old_z - 1.0
                )
                for target_z in reversed(lower_levels):
                    target_rows = current[
                        current['Z_mm'].round(1).eq(round(target_z, 1))
                    ]
                    if target_rows.empty or not any(
                        width + safe_number(row.get('Breite_mm'))
                        <= platform_width + 0.1
                        for _, row in target_rows.iterrows()
                    ):
                        continue
                    occupied = sorted(
                        (
                            max(0.0, safe_number(row.get('Y_mm'))),
                            min(
                                platform_width,
                                safe_number(row.get('Y_mm'))
                                + safe_number(row.get('Breite_mm')),
                            ),
                        )
                        for _, row in target_rows.iterrows()
                    )
                    merged = []
                    for start, end in occupied:
                        if end <= start + 0.1:
                            continue
                        if merged and start <= merged[-1][1] + 0.1:
                            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
                        else:
                            merged.append((start, end))
                    gaps = []
                    cursor = 0.0
                    for start, end in merged:
                        if start - cursor >= width - 0.1:
                            gaps.append((cursor, start))
                        cursor = max(cursor, end)
                    if platform_width - cursor >= width - 0.1:
                        gaps.append((cursor, platform_width))
                    y_candidates = {
                        round(value, 1)
                        for start, end in gaps
                        for value in (start, end - width, start + (end - start - width) / 2.0)
                    }
                    x_candidates = {
                        round(max(0.0, min(max_x, safe_number(upper.get('X_mm')))), 1),
                        round(max(0.0, min(max_x, platform_center_x - length / 2.0)), 1),
                    }
                    for y in sorted(y_candidates):
                        for x in sorted(x_candidates):
                            candidate = result.copy()
                            candidate.loc[upper_idx, ['X_mm', 'Y_mm', 'Z_mm']] = [
                                x, y, round(target_z, 1),
                            ]
                            if not _valid(
                                candidate, ratios, upper_idx,
                                baseline_edges=side_pair_baseline_edges,
                            ):
                                continue
                            new_cog = _load_center_of_gravity_values_for_platform(candidate, prow)
                            if (
                                abs(safe_number(new_cog.get('Schwerpunkt_Abstand_X_mm')))
                                > accepted_cog_limit[0] + 1.0
                                or abs(safe_number(new_cog.get('Schwerpunkt_Abstand_Y_mm')))
                                > accepted_cog_limit[1] + max(1.0, platform_width * 0.05)
                            ):
                                continue
                            score = (
                                target_z,
                                abs(safe_number(new_cog.get('Schwerpunkt_Abstand_X_mm'))),
                                abs(safe_number(new_cog.get('Schwerpunkt_Abstand_Y_mm'))),
                            )
                            if pair_best is None or score < pair_best[0]:
                                pair_best = (score, candidate, upper_idx)
            if pair_best is None:
                break
            _, result, moved = pair_best
            if 'Ebene' in result.columns:
                value = str(result.loc[moved, 'Ebene'])
                if 'quer verdichtet' not in value:
                    result.loc[moved, 'Ebene'] = f'{value} / quer verdichtet'

        for _ in range(max_moves_per_platform):
            if budget.expired(pname):
                break
            current = result.loc[_real_mask(result, pname)].copy()
            state = init_platform_state(prow, base_z, safe_number(prow.get('Einlage_zwischen_Lagen_mm'), 0.0), 0.0)
            state['placements'] = result[result['Pritsche'].astype(str).eq(pname)].to_dict('records')
            ratios = {i: _support_area_ratio_for_candidate(state, r['X_mm'], r['Y_mm'], r['Z_mm'], r['Länge_mm'], r['Breite_mm']) for i, r in current.iterrows()}
            best = None
            for idx, row in current.sort_values('Z_mm', ascending=False, kind='stable').iterrows():
                if budget.expired(pname):
                    break
                if bundles_only and str(row.get('Typ', '')).strip() != 'Bund':
                    continue
                if str(row.get(atomic_group_column, '')).strip():
                    continue
                if str(row.get('Einheit_ID', '')) in fixed_parent_ids:
                    continue
                others = current.drop(index=idx)
                # Die eigene Ebene erlaubt zusätzlich echtes 2D-Nachrücken
                # (hintereinander oder nebeneinander), auch ohne Absenkung.
                zs = sorted(set([row['Z_mm'], base_z] + [r['Z_mm'] + r['Höhe_mm'] for _, r in others.iterrows() if r['Z_mm'] + r['Höhe_mm'] < row['Z_mm'] - 1]))
                old_layer = current[current['Z_mm'].round(1).eq(round(row['Z_mm'], 1))]
                old_span = ((old_layer['X_mm'] + old_layer['Länge_mm']).max() - old_layer['X_mm'].min()) * ((old_layer['Y_mm'] + old_layer['Breite_mm']).max() - old_layer['Y_mm'].min())
                max_x = safe_number(prow.get('Länge_mm'), 0.0) + safe_number(prow.get('Überhang_vorne_mm'), 0.0) + safe_number(prow.get('Überhang_hinten_mm'), 0.0) - row['Länge_mm']
                for z in zs:
                    if budget.expired(pname):
                        break
                    if best is not None and z > best[0][0] + 0.1:
                        break
                    # Nur Kanten von Teilen berücksichtigen, die auf der
                    # Zielhöhe kollidieren oder direkt tragen können. Kanten
                    # weit entfernter Lagen vervielfachten die Laufzeit ohne
                    # zusätzliche sinnvolle Positionen.
                    relevant = others[
                        (
                            (others['Z_mm'] < z + row['Höhe_mm'] - 0.1)
                            & ((others['Z_mm'] + others['Höhe_mm']) > z + 0.1)
                        )
                        | ((others['Z_mm'] + others['Höhe_mm'] - z).abs() <= 1.0)
                    ]
                    xs = {0.0, max_x, row['X_mm']}
                    max_y = safe_number(prow.get('Breite_mm'), 0.0) - row['Breite_mm']
                    ys = {0.0, max_y, row['Y_mm']}
                    for _, other in relevant.iterrows():
                        xs.update([other['X_mm'] - row['Länge_mm'], other['X_mm'] + other['Länge_mm']])
                        ys.update([other['Y_mm'] - row['Breite_mm'], other['Y_mm'] + other['Breite_mm']])
                    xs = sorted({round(float(x), 1) for x in xs if -0.1 <= float(x) <= max_x + 0.1})
                    ys = sorted({round(float(y), 1) for y in ys if -0.1 <= float(y) <= max_y + 0.1})
                    found_at_z = False
                    for x in xs:
                        if budget.expired(pname):
                            break
                        for y in ys:
                            if budget.expired(pname):
                                break
                            candidate_box = (float(x), float(x) + row['Länge_mm'], float(y), float(y) + row['Breite_mm'],
                                             float(z), float(z) + row['Höhe_mm'])
                            if any(
                                (box := _row_box_values(other)) is not None
                                and _boxes_overlap_3d(candidate_box, box, tol=1.0)
                                for _, other in others.iterrows()
                            ):
                                continue
                            candidate_ratio = _support_area_ratio_for_candidate(
                                state, x, y, z, row['Länge_mm'], row['Breite_mm']
                            )
                            if candidate_ratio + 1e-6 < minimum:
                                continue
                            tmp = result.copy()
                            tmp.loc[idx, ['X_mm', 'Y_mm', 'Z_mm']] = [round(x, 1), round(y, 1), round(z, 1)]
                            tmp = _sync_planned_support_rows_to_load(tmp)
                            if abs(z - row['Z_mm']) < 0.1:
                                new_layer = tmp.loc[_real_mask(tmp, pname)]
                                new_layer = new_layer[new_layer['Z_mm'].round(1).eq(round(z, 1))]
                                new_span = ((new_layer['X_mm'] + new_layer['Länge_mm']).max() - new_layer['X_mm'].min()) * ((new_layer['Y_mm'] + new_layer['Breite_mm']).max() - new_layer['Y_mm'].min())
                                if new_span >= old_span - 0.1:
                                    continue
                            if not _valid(tmp, ratios, idx):
                                continue
                            new_cog = _load_center_of_gravity_values_for_platform(tmp, prow)
                            # Einzelne Kaskadenschritte dürfen gegenüber dem
                            # unmittelbar vorherigen Zwischenschritt abweichen;
                            # die ursprüngliche Planung bleibt die harte Grenze.
                            if (abs(safe_number(new_cog.get('Schwerpunkt_Abstand_X_mm'), 0.0)) > accepted_cog_limit[0] + 0.1
                                    or abs(safe_number(new_cog.get('Schwerpunkt_Abstand_Y_mm'), 0.0)) > accepted_cog_limit[1] + 0.1):
                                continue
                            score = (z, abs(x - row['X_mm']) + abs(y - row['Y_mm']))
                            if best is None or score < best[0]:
                                best = (score, tmp, idx)
                                found_at_z = True
                    if found_at_z:
                        break
            if best is None:
                break
            _, result, moved = best
            if 'Ebene' in result.columns and 'konservativ verdichtet' not in str(result.loc[moved, 'Ebene']):
                result.loc[moved, 'Ebene'] = f"{result.loc[moved, 'Ebene']} / konservativ verdichtet"
    return result


def _effective_multilayer_support_ratio(
    requested_ratio: float,
    enable_multilayer_compaction: bool,
) -> float:
    """Return the voluntary support floor used by optional multilayer search."""
    requested = max(0.0, min(1.0, float(requested_ratio)))
    return max(requested, 0.35) if enable_multilayer_compaction else requested


@with_compaction_budget

def _loading_layout_quality(placements_df: pd.DataFrame, platform: pd.Series) -> Dict[str, float]:
    """Vergleicht ausschliesslich echte Ladungen auf derselben Pritsche.

    Der Schwerpunkt nutzt exakt dieselbe gewichtsbezogene Berechnung wie
    Zusammenfassung, BSD und PDF. Auflager werden nicht als Ladung gezählt.
    """
    empty = {
        'sp_mm': float('inf'), 'overhang_mm': float('inf'),
        'height_mm': float('inf'), 'alignment_mm': float('inf'),
        'score': float('inf'),
    }
    if placements_df is None or placements_df.empty or 'Typ' not in placements_df.columns:
        return empty
    real = placements_df[placements_df['Typ'].apply(_is_real_load_type_value)].copy()
    pname = str(platform.get('Pritsche', ''))
    if 'Pritsche' in real.columns:
        real = real[real['Pritsche'].astype(str).eq(pname)]
    if real.empty:
        return empty
    deck_len = safe_number(platform.get('Länge_mm'), 0.0)
    deck_back = safe_number(platform.get('Überhang_hinten_mm'), 0.0)
    cog = _load_center_of_gravity_values_for_platform(placements_df, platform)
    sp = abs(safe_number(cog.get('Schwerpunkt_Abstand_X_mm'), 0.0))
    x = pd.to_numeric(real['X_mm'], errors='coerce')
    lengths = pd.to_numeric(real['Länge_mm'], errors='coerce')
    z = pd.to_numeric(real['Z_mm'], errors='coerce')
    heights = pd.to_numeric(real['Höhe_mm'], errors='coerce')
    if x.isna().any() or lengths.isna().any() or z.isna().any() or heights.isna().any():
        return empty
    overhang = (
        max(0.0, deck_back - float(x.min()))
        + max(0.0, float((x + lengths).max()) - (deck_back + deck_len))
    )
    max_height = float((z + heights).max())
    # Zwei saubere X-Spuren haben wenig Streuung; schiefe, einzeln
    # verschobene Lagen erhalten einen grösseren Strafwert.
    centers = (x + lengths / 2.0)[lengths < deck_len * 0.8].tolist()
    alignment = 0.0
    if len(centers) >= 3:
        left, right = min(centers), max(centers)
        for _ in range(6):
            group_left = [v for v in centers if abs(v - left) <= abs(v - right)]
            group_right = [v for v in centers if abs(v - left) > abs(v - right)]
            if not group_left or not group_right:
                break
            left = sum(group_left) / len(group_left)
            right = sum(group_right) / len(group_right)
        alignment = sum(min(abs(v - left), abs(v - right)) for v in centers) / len(centers)
    return {
        'sp_mm': sp,
        'overhang_mm': overhang,
        'height_mm': max_height,
        'alignment_mm': alignment,
        'score': sp * 10.0 + overhang * 0.5 + max_height * 0.1 + alignment,
    }


def _loading_platform_geometry_safe(placements_df: pd.DataFrame, platform: pd.Series) -> bool:
    """Kein Rücksetzen auf eine geometrisch/physisch unsichere Rohposition."""
    if placements_df is None or placements_df.empty:
        return False
    deck = pd.DataFrame([platform])
    return (
        find_geometry_conflicts(placements_df, deck).empty
        and _pinned_manual_support_chain_issues(placements_df, deck).empty
        and _pinned_manual_physical_conflicts(placements_df).empty
    )


def apply_main_loading_postprocess(
    placements_df: pd.DataFrame,
    summary_df: Optional[pd.DataFrame],
    platforms_used_df: pd.DataFrame,
    gap_mm: float = 0.0,
    center_geometric: bool = True,
    enable_multilayer_compaction: bool = False,
    bundles_only_compaction: bool = False,
    avoid_unnecessary_overhang: bool = False,
    enable_area_search: bool = False,
    area_allow_stack: bool = True,
    area_prefer_support_quality: bool = True,
    wide_integrated_compare: bool = False,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """V124: Gemeinsame Nachlogik für Hauptverladung und selektive Neuberechnung.

    Damit die Funktion „Welche Fuhre / Pritsche neu rechnen?“ keine eigene,
    vereinfachte Logik nutzt. Sie verwendet dieselbe Ausrichtung, Kollisions-
    prüfung, Schwerpunkt-/Gewichtslogik und Überhang-Korrektur wie die normale
    Hauptverladung – nur mit den Bauteilen der ausgewählten Fuhre.
    """
    if placements_df is None or placements_df.empty or platforms_used_df is None or platforms_used_df.empty:
        clean_pl = placements_df.copy() if placements_df is not None else pd.DataFrame()
        clean_sum = summary_df.copy() if summary_df is not None else pd.DataFrame()
        return clean_pl, clean_sum

    result = clean_placements_dataframe(placements_df)
    # Rohpositionen je Pritsche als unveraenderliche Referenz behalten.
    # Ohne diesen Schutz konnte die Nachbearbeitung die bereits gepruefte
    # Schwerpunktlage um mehrere hundert Millimeter verschieben.
    original_placements = result.copy()
    platforms_local = platforms_used_df.copy()
    if center_geometric:
        result = center_placements_geometrically(result, platforms_local)
        result = center_length_groups_from_platform_center(
            result,
            platforms_local,
            avoid_unnecessary_overhang=avoid_unnecessary_overhang,
        )
        result = resolve_x_collisions_by_layer(result, platforms_local, gap_mm=gap_mm)
        # Schwerpunkt/Gewicht in der Hauptlogik bewerten und zusätzlich konservativ
        # innerhalb gültiger Lagen korrigieren, wenn der Block nicht weiter wandern kann.
        result = improve_longitudinal_weight_balance(result, platforms_local, gap_mm=gap_mm)
        result = resolve_x_collisions_by_layer(result, platforms_local, gap_mm=gap_mm)
        result = shift_x_to_use_front_overhang(result, platforms_local)
        if enable_multilayer_compaction:
            compaction_platforms = platforms_local.copy()
            support_column = (
                'Mindest_Stützbreite_%'
                if 'Mindest_Stützbreite_%' in compaction_platforms.columns
                else 'Mindest_Stuetzbreite_%'
            )
            if support_column not in compaction_platforms.columns:
                compaction_platforms[support_column] = (
                    _effective_multilayer_support_ratio(0.0, True) * 100.0
                )
            else:
                compaction_platforms[support_column] = pd.to_numeric(
                    compaction_platforms[support_column], errors='coerce'
                ).fillna(0.0).apply(
                    lambda value: _effective_multilayer_support_ratio(
                        float(value) / 100.0, True
                    ) * 100.0
                )
            result = compact_adjacent_loading_layers(
                result, compaction_platforms, gap_mm=gap_mm, bundles_only=bundles_only_compaction
            )
            result = _sync_planned_support_rows_to_load(result)
            result = compact_placements_conservatively(
                result, compaction_platforms, bundles_only=bundles_only_compaction
            )
            result = _sync_planned_support_rows_to_load(result)
            result = center_upper_single_stacks_laterally(result, compaction_platforms)
            result = _sync_planned_support_rows_to_load(result)
            result = promote_early_narrow_fillers_to_top(result, compaction_platforms)
            result = _sync_planned_support_rows_to_load(result)
            result = repack_upper_ranked_rows_compactly(result, compaction_platforms)
            result = _sync_planned_support_rows_to_load(result)
            result = repack_terminal_cascade_deterministically(
                result, compaction_platforms
            )
            result = _sync_planned_support_rows_to_load(result)
    # Nachbearbeitung nur behalten, wenn die vorangehende, sicher gepruefte
    # Pritschenposition nicht verschlechtert wurde. Explizit gewaehlte
    # Laengsstapel bleiben grundsaetzlich auf ihren geprueften X/Y/Z-Werten.
    # Die Entscheidung ist strikt pritschenbezogen: keine Neuzuordnung von
    # Bauteilen oder Vermischung unterschiedlicher WP.
    revert_platforms: List[str] = []
    for _, deck in platforms_local.iterrows():
        pname = str(deck.get('Pritsche', ''))
        old_rows = original_placements.loc[
            original_placements['Pritsche'].astype(str).eq(pname)
        ].copy()
        new_rows = result.loc[result['Pritsche'].astype(str).eq(pname)].copy()
        if old_rows.empty or new_rows.empty:
            continue
        old_ids = sorted(_loaded_block_unit_ids_for_quality(old_rows))
        new_ids = sorted(_loaded_block_unit_ids_for_quality(new_rows))
        old_safe = _loading_platform_geometry_safe(old_rows, deck)
        new_safe = _loading_platform_geometry_safe(new_rows, deck)
        if wide_integrated_compare:
            old_safe = old_safe and not resultant_issues(old_rows, deck)
            new_safe = new_safe and not resultant_issues(new_rows, deck)
        # Keine unvollstaendige oder physisch kollidierende Nachbearbeitung
        # akzeptieren: nur eine nachgewiesen gueltige Rohverladung restaurieren.
        if old_safe and (old_ids != new_ids or not new_safe):
            revert_platforms.append(pname)
            continue
        if old_ids != new_ids:
            continue
        protected_stacks = (
            'Ebene' in old_rows.columns
            and old_rows['Ebene'].astype(str).str.contains(
                r'Zwei Längsstapel|Geordnete Laengsstapel', regex=True
            ).any()
        )
        before = _loading_layout_quality(old_rows, deck)
        after = _loading_layout_quality(new_rows, deck)
        worse_final_position = (
            after['sp_mm'] > before['sp_mm'] + 1.0
            or after['overhang_mm'] > before['overhang_mm'] + 1.0
            or after['height_mm'] > before['height_mm'] + 1.0
        )
        if (protected_stacks or worse_final_position) and old_safe:
            revert_platforms.append(pname)
    if revert_platforms:
        untouched = result.loc[
            ~result['Pritsche'].astype(str).isin(revert_platforms)
        ].copy()
        originals = original_placements.loc[
            original_placements['Pritsche'].astype(str).isin(revert_platforms)
        ].copy()
        result = pd.concat([untouched, originals], ignore_index=True)
    if enable_area_search:
        result = improve_loading_area_distribution(
            result, platforms_local, gap_mm=gap_mm, allow_stack=area_allow_stack,
            prefer_support_quality=area_prefer_support_quality,
            wide_integrated_compare=wide_integrated_compare,
            avoid_extra_overhang=avoid_unnecessary_overhang,
        )
    new_summary = recompute_summary_from_placements(result, platforms_local)
    return result, new_summary


def improve_loading_area_distribution(placements, platforms, gap_mm=0., allow_stack=True,
                                      prefer_support_quality=True, wide_integrated_compare=False,
                                      avoid_extra_overhang=False):
    """Additional free-surface search after legacy centering, never before it."""
    from loading_area_search import try_area_layout, try_balanced_wide_pairs
    import time

    deadline = time.monotonic() + 30.
    result = placements.copy()
    for _, deck in platforms.iterrows():
        budget = min(8., deadline - time.monotonic())
        if budget <= 0 and not wide_integrated_compare:
            break
        mask = result.Pritsche.astype(str).eq(str(deck.Pritsche))
        source = result.loc[mask].copy()
        if source.empty:
            continue

        def make_state():
            state = init_platform_state(
                deck, safe_number(deck.get('Kantholz_erste_Lage_mm'), 80.),
                safe_number(deck.get('Einlage_zwischen_Lagen_mm'), 40.), gap_mm,
            )
            state.update(
                area_allow_stack=allow_stack,
                prefer_support_quality=prefer_support_quality,
                max_unsupported_length_percent=safe_number(deck.get('Max_freier_Überhang_Länge_%')),
                max_unsupported_side_percent=safe_number(deck.get('Max_freier_Überhang_seitlich_%')),
            )
            return state

        def validate(candidate):
            decks = pd.DataFrame([deck])
            return (
                find_geometry_conflicts(candidate, decks).empty
                and _pinned_manual_support_chain_issues(candidate, decks).empty
                and _pinned_manual_physical_conflicts(candidate).empty
                and (not wide_integrated_compare or not resultant_issues(candidate, deck))
            )

        def place(state, unit, x, y, z, l, w, h, mass):
            return can_place_stable(state, unit, x, y, z, l, w, h, mass) and (
                not wide_integrated_compare or candidate_resultant_ok(state, unit, x, y, z, l, w, h, mass))

        candidate = (try_area_layout(
            source, deck, make_state=make_state, can_place=place,
            commit=commit_place, validate=validate, seconds=budget,
            exact_rounded_weights=wide_integrated_compare,
        ) if budget > 0 else source)
        if wide_integrated_compare and allow_stack:
            candidate = try_balanced_wide_pairs(
                candidate, deck, make_state=make_state, can_place=can_place_stable,
                commit=commit_place,
                validate=lambda c: validate(c) and compute_loading_warnings(c, pd.DataFrame([deck])).empty,
                avoid_extra_overhang=avoid_extra_overhang,
            )
        if candidate is not source:
            result = pd.concat([result.loc[~mask], candidate], ignore_index=True)
    return result


def _loaded_block_unit_ids_for_quality(placements_df: pd.DataFrame) -> List[str]:
    """Unveraenderliche Menge echter Ladeeinheiten pro einzelner Pritsche."""
    if placements_df is None or placements_df.empty or 'Typ' not in placements_df.columns:
        return []
    real = placements_df.loc[placements_df['Typ'].apply(_is_real_load_type_value)]
    return real['Einheit_ID'].dropna().astype(str).tolist()


def normalize_y_from_platform_center(placements_df: pd.DataFrame, platforms_df: pd.DataFrame) -> pd.DataFrame:
    """Richtet die Y-Positionen praxisnah von der Pritschenmitte aus.

    Ziel:
    - 1200-mm-Elemente links/rechts treffen sich an der Pritschenmitte.
    - nur wirklich breite Elemente werden mittig geführt.
    - einzelne obere Restbunde werden NICHT mittig gezogen.
    - dadurch bleibt die reale Auflage links/rechts nachvollziehbar.
    """
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()

    result = placements_df.copy()
    if 'Pritsche' not in result.columns:
        return result

    for col in ['Y_mm', 'Z_mm', 'Breite_mm']:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')

    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    p_lookup = {str(r.get('Pritsche', '')): r for _, r in platforms_df.iterrows()}

    for pname, prow in p_lookup.items():
        width = safe_number(prow.get('Breite_mm'), 0.0)
        if width <= 0:
            continue
        center = width / 2.0
        mask = (
            result['Pritsche'].astype(str).eq(pname)
            & result['Y_mm'].notna()
            & result['Z_mm'].notna()
            & result['Breite_mm'].notna()
            & ~result.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
        )
        if not mask.any():
            continue

        real = result.loc[mask].copy()
        top_z = float(real['Z_mm'].max()) if not real.empty else None

        for idx, row in real.iterrows():
            bw = safe_number(row.get('Breite_mm'), 0.0)
            if bw <= 0 or bw > width:
                continue
            z = safe_number(row.get('Z_mm'), 0.0)
            y = safe_number(row.get('Y_mm'), 0.0)
            y_mid = y + bw / 2.0

            # Breite Elemente / fast volle Pritschenbreite: sauber mittig.
            if bw >= width * 0.75:
                new_y = (width - bw) / 2.0
            else:
                # Normale 1200er/1180er Restbunde: NICHT mittig.
                # Sie werden links oder rechts an der Pritschenmitte ausgerichtet,
                # damit sie real auf einem Stapel aufliegen und nicht optisch überschneiden.
                new_y = center - bw if y_mid <= center else center
                # Sicherheit gegen negative Werte bei leicht breiteren Elementen.
                new_y = max(0.0, min(new_y, width - bw))

            result.at[idx, 'Y_mm'] = round(new_y, 1)

    return result


@with_compaction_budget
def center_upper_single_stacks_laterally(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
) -> pd.DataFrame:
    """Center coherent upper single-column stacks when lateral balance improves."""
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()

    result = placements_df.copy()
    required = {'Pritsche', 'X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm'}
    if not required.issubset(result.columns):
        return result

    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg']:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')

    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    platform_lookup = {str(row.get('Pritsche', '')): row for _, row in platforms_df.iterrows()}

    def _overlap_2d(a: pd.Series, b: pd.Series) -> bool:
        return (
            min(
                safe_number(a.get('X_mm')) + safe_number(a.get('Länge_mm')),
                safe_number(b.get('X_mm')) + safe_number(b.get('Länge_mm')),
            )
            > max(safe_number(a.get('X_mm')), safe_number(b.get('X_mm'))) + 1.0
            and min(
                safe_number(a.get('Y_mm')) + safe_number(a.get('Breite_mm')),
                safe_number(b.get('Y_mm')) + safe_number(b.get('Breite_mm')),
            )
            > max(safe_number(a.get('Y_mm')), safe_number(b.get('Y_mm'))) + 1.0
        )

    for pname, prow in platform_lookup.items():
        if compaction_budget().expired(pname):
            continue
        platform_width = safe_number(prow.get('Breite_mm'), 0.0)
        if platform_width <= 0:
            continue
        real_mask = (
            result['Pritsche'].astype(str).eq(pname)
            & result['X_mm'].notna()
            & result['Y_mm'].notna()
            & result['Z_mm'].notna()
            & ~result.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
        )
        real = result.loc[real_mask].copy()
        if real.empty:
            continue
        layers = [
            (float(z_key), group.copy())
            for z_key, group in real.groupby(real['Z_mm'].round(1), sort=True)
        ]

        for layer_pos in range(1, len(layers)):
            _z, layer = layers[layer_pos]
            _lower_z, lower_layer = layers[layer_pos - 1]
            if len(layer) != 1 or len(lower_layer) < 2:
                continue

            first_idx = layer.index[0]
            first = result.loc[first_idx]
            first_width = safe_number(first.get('Breite_mm'), 0.0)
            if first_width <= 0 or first_width >= platform_width * 0.75:
                continue

            chain = [first_idx]
            previous = first
            for next_pos in range(layer_pos + 1, len(layers)):
                _next_z, next_layer = layers[next_pos]
                if len(next_layer) != 1:
                    break
                next_idx = next_layer.index[0]
                next_row = result.loc[next_idx]
                direct_contact = abs(
                    safe_number(next_row.get('Z_mm'))
                    - safe_number(previous.get('Z_mm'))
                    - safe_number(previous.get('Höhe_mm'))
                ) <= 2.0
                same_width = abs(safe_number(next_row.get('Breite_mm')) - first_width) <= 2.0
                if not direct_contact or not same_width or not _overlap_2d(previous, next_row):
                    break
                chain.append(next_idx)
                previous = next_row

            if len(chain) < 2:
                continue

            target_y = round((platform_width - first_width) / 2.0, 1)
            if max(abs(safe_number(result.loc[idx, 'Y_mm']) - target_y) for idx in chain) < 1.0:
                continue

            candidate = result.copy()
            moved_ids = set()
            for idx in chain:
                old_y = safe_number(candidate.loc[idx, 'Y_mm'])
                delta_y = target_y - old_y
                candidate.at[idx, 'Y_mm'] = target_y
                if 'Einheit_ID' in candidate.columns:
                    parent_id = str(candidate.loc[idx, 'Einheit_ID'])
                    moved_ids.add(parent_id)
                    if 'Auflager_fuer' in candidate.columns:
                        attached = (
                            candidate['Pritsche'].astype(str).eq(pname)
                            & candidate['Auflager_fuer'].astype(str).eq(parent_id)
                        )
                        candidate.loc[attached, 'Y_mm'] = (
                            pd.to_numeric(candidate.loc[attached, 'Y_mm'], errors='coerce')
                            + delta_y
                        ).round(1)

            platform_candidate = candidate[candidate['Pritsche'].astype(str).eq(pname)].copy()
            conflicts = find_geometry_conflicts(platform_candidate, pd.DataFrame([prow]))
            if conflicts is not None and not conflicts.empty:
                continue

            minimum = _effective_multilayer_support_ratio(
                safe_number(
                    prow.get('Mindest_Stützbreite_%', prow.get('Mindest_Stuetzbreite_%')),
                    35.0,
                ) / 100.0,
                True,
            )
            _underbau, support_warnings = calculate_underbau_rows_for_platform(
                candidate,
                prow,
                min_support_ratio=minimum,
            )
            if support_warnings is not None and not support_warnings.empty and moved_ids:
                moved_warnings = support_warnings[
                    support_warnings.get('Einheit_ID', pd.Series(dtype=str)).astype(str).isin(moved_ids)
                ]
                if not moved_warnings.empty:
                    continue

            before_cog = _load_center_of_gravity_values_for_platform(result, prow)
            after_cog = _load_center_of_gravity_values_for_platform(candidate, prow)
            if (
                abs(safe_number(after_cog.get('Schwerpunkt_Abstand_Y_mm')))
                >= abs(safe_number(before_cog.get('Schwerpunkt_Abstand_Y_mm'))) - 1.0
            ):
                continue

            result = candidate
            if 'Ebene' in result.columns:
                result.loc[chain, 'Ebene'] = result.loc[chain, 'Ebene'].astype(str).apply(
                    lambda value: value if 'Y-Stapel mittig' in value else f'{value} / Y-Stapel mittig'
                )

    return result


@with_compaction_budget
def promote_early_narrow_fillers_to_top(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
) -> pd.DataFrame:
    """Move an early narrow part from a lower filler position beside the top part."""
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()

    result = placements_df.copy()
    required = {'Pritsche', 'X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm'}
    if not required.issubset(result.columns):
        return result
    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg']:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')

    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}

    def _part_number(row: pd.Series) -> Optional[float]:
        for key in ('Bauteile', 'Bauteilnummer', 'Ansicht_Label'):
            match = re.search(r'\d+(?:[.,]\d+)?', str(row.get(key, '') or ''))
            if match:
                return safe_number(match.group(0).replace(',', '.'), float('nan'))
        return None

    for _, prow in platforms_df.iterrows():
        pname = str(prow.get('Pritsche', ''))
        if compaction_budget().expired(pname):
            continue
        platform_width = safe_number(prow.get('Breite_mm'), 0.0)
        if not pname or platform_width <= 0:
            continue
        mask = (
            result['Pritsche'].astype(str).eq(pname)
            & result['X_mm'].notna() & result['Y_mm'].notna() & result['Z_mm'].notna()
            & ~result.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
        )
        real = result.loc[mask].copy()
        if len(real) < 3:
            continue
        atomic_group_column = '_Atomare_Basisgruppe'
        real['_part_number'] = real.apply(_part_number, axis=1)
        top_z = float(real['Z_mm'].max())
        top = real[real['Z_mm'].round(1).eq(round(top_z, 1))]
        if len(top) != 1:
            continue
        top_idx = top.index[0]
        if str(result.loc[top_idx].get(atomic_group_column, '')).strip():
            continue
        top_width = safe_number(result.loc[top_idx, 'Breite_mm'], 0.0)

        narrow_rows = real[
            (real['Z_mm'] < top_z - 1.0)
            & (real['Breite_mm'] <= platform_width * 0.30)
            & real['_part_number'].notna()
            & real.get(
                atomic_group_column,
                pd.Series('', index=real.index),
            ).astype(str).str.strip().eq('')
        ].sort_values(['_part_number', 'Z_mm'], kind='stable')

        for narrow_idx, narrow in narrow_rows.iterrows():
            if compaction_budget().expired(pname):
                break
            narrow_number = float(narrow['_part_number'])
            later_above = real[
                (real['Z_mm'] > safe_number(narrow.get('Z_mm')) + 1.0)
                & real['_part_number'].notna()
                & (real['_part_number'] > narrow_number)
            ]
            narrow_width = safe_number(narrow.get('Breite_mm'), 0.0)
            combined_width = top_width + narrow_width
            if later_above.empty or narrow_width <= 0 or combined_width > platform_width + 0.1:
                continue

            group_start = (platform_width - combined_width) / 2.0
            layouts = [
                (group_start, group_start + narrow_width),
                (group_start + top_width, group_start),
            ]
            best: Optional[Tuple[float, pd.DataFrame]] = None
            for narrow_y, top_y in layouts:
                candidate = result.copy()
                candidate.loc[narrow_idx, ['Y_mm', 'Z_mm']] = [round(narrow_y, 1), round(top_z, 1)]
                candidate.at[top_idx, 'Y_mm'] = round(top_y, 1)

                on_platform = candidate[candidate['Pritsche'].astype(str).eq(pname)]
                if not find_geometry_conflicts(on_platform, pd.DataFrame([prow])).empty:
                    continue
                minimum = _effective_multilayer_support_ratio(
                    safe_number(
                        prow.get('Mindest_Stützbreite_%', prow.get('Mindest_Stuetzbreite_%')),
                        35.0,
                    ) / 100.0,
                    True,
                )
                _underbau, warnings = calculate_underbau_rows_for_platform(
                    candidate, prow, min_support_ratio=minimum
                )
                if warnings is not None and not warnings.empty:
                    continue
                cog = _load_center_of_gravity_values_for_platform(candidate, prow)
                score = abs(safe_number(cog.get('Schwerpunkt_Abstand_Y_mm')))
                if best is None or score < best[0]:
                    best = (score, candidate)

            if best is not None:
                result = best[1]
                if 'Ebene' in result.columns:
                    for idx in (narrow_idx, top_idx):
                        value = str(result.at[idx, 'Ebene'])
                        if 'frühes Schmalteil oben' not in value:
                            result.at[idx, 'Ebene'] = f'{value} / frühes Schmalteil oben'
                break

    return result


@with_compaction_budget
def repack_upper_ranked_rows_compactly(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
) -> pd.DataFrame:
    """Atomically rebuild upper single rows into the fewest safe lateral rows."""
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()

    result = placements_df.copy()
    required = {'Pritsche', 'X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm'}
    if not required.issubset(result.columns):
        return result
    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg']:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}

    def _fallback_rank(row: pd.Series) -> float:
        for key in ('Bauteile', 'Bauteilnummer', 'Ansicht_Label'):
            match = re.search(r'\d+(?:[.,]\d+)?', str(row.get(key, '') or ''))
            if match:
                return safe_number(match.group(0).replace(',', '.'), float('nan'))
        return float('nan')

    for _, prow in platforms_df.iterrows():
        pname = str(prow.get('Pritsche', ''))
        if compaction_budget().expired(pname):
            continue
        platform_width = safe_number(prow.get('Breite_mm'), 0.0)
        if not pname or platform_width <= 0:
            continue
        mask = (
            result['Pritsche'].astype(str).eq(pname)
            & result['X_mm'].notna() & result['Y_mm'].notna() & result['Z_mm'].notna()
            & ~result.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
        )
        real = result.loc[mask].copy()
        if len(real) < 5:
            continue

        layer_list = [
            (float(z), group.copy())
            for z, group in real.groupby(real['Z_mm'].round(1), sort=True)
        ]
        anchor_pos = None
        for pos in range(len(layer_list) - 1, -1, -1):
            _z, layer = layer_list[pos]
            span_y = float(
                (layer['Y_mm'] + layer['Breite_mm']).max() - layer['Y_mm'].min()
            )
            if len(layer) >= 2 and span_y >= platform_width * 0.90:
                anchor_pos = pos
                break
        if anchor_pos is None or anchor_pos >= len(layer_list) - 1:
            continue

        upper_indices = [
            idx
            for _z, layer in layer_list[anchor_pos + 1:]
            for idx in layer.index
        ]
        upper = real.loc[upper_indices].copy()
        atomic_group_column = '_Atomare_Basisgruppe'
        upper = upper[
            upper.get(
                atomic_group_column,
                pd.Series('', index=upper.index),
            ).astype(str).str.strip().eq('')
        ]
        if len(upper) < 4:
            continue
        heights = pd.to_numeric(upper['Höhe_mm'], errors='coerce')
        if heights.isna().any() or heights.max() - heights.min() > 2.0:
            continue
        if (upper['Breite_mm'] > platform_width * 0.55).any():
            continue

        if 'Logische_Reihenfolge_im_Block' in upper.columns:
            upper['_rank'] = pd.to_numeric(
                upper['Logische_Reihenfolge_im_Block'], errors='coerce'
            )
        else:
            upper['_rank'] = upper.apply(_fallback_rank, axis=1)
        upper['_rank'] = upper['_rank'].where(
            upper['_rank'].notna(), upper.apply(_fallback_rank, axis=1)
        )
        if upper['_rank'].isna().any():
            continue
        upper['_sequence_number'] = upper.apply(_fallback_rank, axis=1)
        if upper['_sequence_number'].notna().all():
            upper = upper.sort_values('_sequence_number', kind='stable')
            consecutive_indices: List[Any] = []
            previous_number: Optional[float] = None
            for idx, row in upper.iterrows():
                number = float(row['_sequence_number'])
                if previous_number is not None and abs(number - previous_number - 1.0) > 0.01:
                    break
                consecutive_indices.append(idx)
                previous_number = number
            upper = upper.loc[consecutive_indices]
            if len(upper) < 4:
                continue
        else:
            upper = upper.sort_values('_rank', kind='stable')

        # Top-down order remains logical. For an odd upper run, prefer the
        # earliest unloading unit as the top singleton. The remaining even
        # run is then paired below it. This keeps the earliest unit clearly
        # accessible without increasing the number of rows.
        top_down_rows: List[List[Any]] = []
        current_row: List[Any] = []
        current_width = 0.0
        upper_items = list(upper.iterrows())
        if len(upper_items) % 2 == 1:
            first_idx, _first_row = upper_items.pop(0)
            top_down_rows.append([first_idx])
        for idx, row in upper_items:
            width = safe_number(row.get('Breite_mm'), 0.0)
            if current_row and current_width + width > platform_width + 0.1:
                top_down_rows.append(current_row)
                current_row = []
                current_width = 0.0
            current_row.append(idx)
            current_width += width
        if current_row:
            top_down_rows.append(current_row)
        if len(top_down_rows) >= len(layer_list[anchor_pos + 1:]):
            continue

        target_bottom_z = min(float(z) for z, _layer in layer_list[anchor_pos + 1:])
        height = float(heights.iloc[0])
        old_top = float((upper['Z_mm'] + upper['Höhe_mm']).max())
        mirror_choices = itertools.product(
            *[(False, True) if len(row_indices) > 1 else (False,)
              for row_indices in top_down_rows]
        )
        best: Optional[Tuple[float, pd.DataFrame]] = None
        for mirrors in mirror_choices:
            if compaction_budget().expired(pname):
                break
            candidate = result.copy()
            bottom_up_rows = list(reversed(top_down_rows))
            for level, row_indices in enumerate(bottom_up_rows):
                top_down_pos = len(top_down_rows) - 1 - level
                ordered = list(reversed(row_indices)) if mirrors[top_down_pos] else list(row_indices)
                row_width = sum(safe_number(candidate.loc[idx, 'Breite_mm']) for idx in ordered)
                cursor = (platform_width - row_width) / 2.0
                for idx in ordered:
                    candidate.loc[idx, ['Y_mm', 'Z_mm']] = [
                        round(cursor, 1),
                        round(target_bottom_z + level * height, 1),
                    ]
                    cursor += safe_number(candidate.loc[idx, 'Breite_mm'])

            candidate_upper = candidate.loc[upper.index]
            new_top = float((candidate_upper['Z_mm'] + candidate_upper['Höhe_mm']).max())
            if new_top >= old_top - 1.0:
                continue
            on_platform = candidate[candidate['Pritsche'].astype(str).eq(pname)]
            if not find_geometry_conflicts(on_platform, pd.DataFrame([prow])).empty:
                continue
            minimum = _effective_multilayer_support_ratio(
                safe_number(
                    prow.get('Mindest_Stützbreite_%', prow.get('Mindest_Stuetzbreite_%')),
                    35.0,
                ) / 100.0,
                True,
            )
            _underbau, warnings = calculate_underbau_rows_for_platform(
                candidate, prow, min_support_ratio=minimum
            )
            if warnings is not None and not warnings.empty:
                continue
            cog = _load_center_of_gravity_values_for_platform(candidate, prow)
            score = abs(safe_number(cog.get('Schwerpunkt_Abstand_Y_mm')))
            if best is None or score < best[0]:
                best = (score, candidate)

        if best is not None:
            result = best[1]
            if 'Ebene' in result.columns:
                for idx in upper.index:
                    value = str(result.at[idx, 'Ebene'])
                    if 'obere Restgruppe atomar' not in value:
                        result.at[idx, 'Ebene'] = f'{value} / obere Restgruppe atomar'

    return result


@with_compaction_budget
def repack_terminal_cascade_deterministically(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
) -> pd.DataFrame:
    """Rebuild the complete run above terminal six as one validated cascade."""
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()
    result = placements_df.copy()
    required = {
        'Pritsche', 'X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm',
        'Höhe_mm', 'Logische_Reihenfolge_im_Block',
    }
    if not required.issubset(result.columns):
        return result
    for col in required - {'Pritsche'} | {'Gewicht_kg'}:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')
    helpers = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}

    for _, prow in platforms_df.iterrows():
        pname = str(prow.get('Pritsche', ''))
        if compaction_budget().expired(pname):
            continue
        width = safe_number(prow.get('Breite_mm'), 0.0)
        mask = (
            result['Pritsche'].astype(str).eq(pname)
            & result['X_mm'].notna() & result['Y_mm'].notna() & result['Z_mm'].notna()
            & ~result.get('Typ', pd.Series('', index=result.index)).astype(str).isin(helpers)
        )
        ranked = result.loc[mask].dropna(
            subset=['Logische_Reihenfolge_im_Block']
        ).sort_values('Logische_Reihenfolge_im_Block', kind='stable')
        if len(ranked) < 11 or width <= 0:
            continue

        terminal = ranked.tail(6)
        terminal_ranks = terminal['Logische_Reihenfolge_im_Block'].tolist()
        if (
            any(abs(terminal_ranks[i + 1] - terminal_ranks[i] - 1.0) > 0.1 for i in range(5))
            or terminal['Höhe_mm'].max() - terminal['Höhe_mm'].min() > 1.0
            or (
                'Profil' in terminal.columns
                and terminal['Profil'].astype(str).nunique(dropna=False) != 1
            )
        ):
            continue

        terminal_first_rank = float(terminal_ranks[0])
        preceding = ranked[
            ranked['Logische_Reihenfolge_im_Block'] < terminal_first_rank - 0.1
        ]
        if len(preceding) < 5:
            continue
        run_height = float(preceding.iloc[-1]['Höhe_mm'])
        run_indices: List[Any] = []
        expected_rank = terminal_first_rank - 1.0
        for idx, row in preceding.iloc[::-1].iterrows():
            rank = safe_number(row.get('Logische_Reihenfolge_im_Block'), float('nan'))
            if (
                not math.isfinite(rank)
                or abs(rank - expected_rank) > 0.1
                or abs(safe_number(row.get('Höhe_mm')) - run_height) > 1.0
            ):
                break
            run_indices.append(idx)
            expected_rank -= 1.0
        run_indices.reverse()
        if len(run_indices) < 5:
            continue
        run = result.loc[run_indices].sort_values(
            'Logische_Reihenfolge_im_Block', kind='stable'
        )
        base_five = run.tail(5)
        narrow = list(base_five.sort_values(
            ['Breite_mm', 'Logische_Reihenfolge_im_Block'], kind='stable'
        ).head(2).index)
        third = next((
            idx for idx in reversed(list(base_five.index))
            if idx not in narrow
            and sum(safe_number(result.loc[i, 'Breite_mm']) for i in narrow + [idx]) <= width + 0.1
            and sum(
                safe_number(result.loc[i, 'Breite_mm'])
                for i in base_five.index if i not in narrow + [idx]
            ) <= width + 0.1
        ), None)
        if third is None:
            continue

        # Narrowest-latest | narrowest-earliest | latest compatible wide part.
        lower = [narrow[-1], narrow[0], third]
        upper = [idx for idx in base_five.index if idx not in lower]
        earlier = list(run.iloc[:-5].index)
        top_down: List[List[Any]] = []
        if len(earlier) % 2:
            top_down.append([earlier.pop(0)])
        while earlier:
            pair, earlier = earlier[:2], earlier[2:]
            if sum(safe_number(result.loc[idx, 'Breite_mm']) for idx in pair) > width + 0.1:
                top_down = []
                break
            top_down.append(pair)
        if len(run) > 5 and not top_down:
            continue
        rows = [lower, upper] + list(reversed(top_down))
        base_z = float((terminal['Z_mm'] + terminal['Höhe_mm']).max())
        before_cog = _load_center_of_gravity_values_for_platform(result, prow)
        best: Optional[Tuple[float, pd.DataFrame]] = None

        for mirrors in itertools.product(*[
            (False, True) if len(row) > 1 else (False,) for row in rows
        ]):
            if compaction_budget().expired(pname):
                break
            candidate = result.copy()
            for level, (row, mirror) in enumerate(zip(rows, mirrors)):
                ordered = list(reversed(row)) if mirror else row
                row_width = sum(safe_number(candidate.loc[idx, 'Breite_mm']) for idx in ordered)
                cursor = (width - row_width) / 2.0
                for idx in ordered:
                    candidate.loc[idx, ['Y_mm', 'Z_mm']] = [
                        round(cursor, 1), round(base_z + level * run_height, 1)
                    ]
                    cursor += safe_number(candidate.loc[idx, 'Breite_mm'])
            on_platform = candidate[candidate['Pritsche'].astype(str).eq(pname)]
            if not find_geometry_conflicts(on_platform, pd.DataFrame([prow])).empty:
                continue
            minimum = _effective_multilayer_support_ratio(
                safe_number(
                    prow.get('Mindest_Stützbreite_%', prow.get('Mindest_Stuetzbreite_%')),
                    35.0,
                ) / 100.0,
                True,
            )
            _supports, warnings = calculate_underbau_rows_for_platform(
                candidate, prow, min_support_ratio=minimum
            )
            if warnings is not None and not warnings.empty:
                continue
            after_cog = _load_center_of_gravity_values_for_platform(candidate, prow)
            if (
                abs(safe_number(after_cog.get('Schwerpunkt_Abstand_X_mm')))
                > abs(safe_number(before_cog.get('Schwerpunkt_Abstand_X_mm'))) + 1.0
                or abs(safe_number(after_cog.get('Schwerpunkt_Abstand_Y_mm')))
                > abs(safe_number(before_cog.get('Schwerpunkt_Abstand_Y_mm'))) + 1.0
            ):
                continue
            score = abs(safe_number(after_cog.get('Schwerpunkt_Abstand_Y_mm')))
            if best is None or score < best[0]:
                best = (score, candidate)

        if best is not None:
            result = best[1]
            group_col = '_Atomare_Basisgruppe'
            if group_col not in result.columns:
                result[group_col] = ''
            group_id = f'{pname}:deterministic-terminal-cascade'
            result.loc[run.index, group_col] = group_id
            if 'Ebene' in result.columns:
                result.loc[run.index, 'Ebene'] = result.loc[run.index, 'Ebene'].astype(str).apply(
                    lambda value: value if 'terminale Kaskade atomar' in value
                    else f'{value} / terminale Kaskade atomar'
                )
    return result


def invert_vertical_order_by_platform(placements_df: pd.DataFrame, platforms_df: pd.DataFrame) -> pd.DataFrame:
    """Spiegelt die Z-Reihenfolge je belegter Pritsche.

    Zweck: Bei aufsteigender Hauptattribut-Sortierung soll die niedrigste Nummer
    oben liegen. Die Verteilung auf die Pritschen bleibt trotzdem global
    fortlaufend. Es werden keine Bunde aufgelöst und keine X/Y-Positionen
    verändert; nur die Z-Lage der fertigen Verladeeinheiten wird je Pritsche
    gespiegelt.
    """
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame()

    result = placements_df.copy()
    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm']:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')

    platform_lookup = {str(row.get('Pritsche', '')): row for _, row in platforms_df.iterrows()}
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}

    for pname, prow in platform_lookup.items():
        mask = (
            result['Pritsche'].astype(str).eq(pname)
            & result['Z_mm'].notna()
            & result['Höhe_mm'].notna()
            & ~result.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
        )
        if not mask.any():
            continue
        base_height = safe_number(prow.get('Kantholz_erste_Lage_mm'), 0.0)
        top_z = float((result.loc[mask, 'Z_mm'] + result.loc[mask, 'Höhe_mm']).max())
        # Jede Einheit bleibt als Block erhalten. Nur die Höhe wird gespiegelt.
        new_z = base_height + (top_z - (result.loc[mask, 'Z_mm'] + result.loc[mask, 'Höhe_mm']))
        result.loc[mask, 'Z_mm'] = new_z.round(1)
        if 'Ebene' in result.columns:
            result.loc[mask, 'Ebene'] = result.loc[mask, 'Ebene'].astype(str).apply(
                lambda v: v if 'niedrigste oben' in v.lower() else f'{v} / niedrigste oben'
            )
    return result


def repack_loaded_platforms_for_lowest_on_top(
    loaded_try: pd.DataFrame,
    units_ordered: pd.DataFrame,
    trip_platforms: pd.DataFrame,
    base_default: float,
    layer_default: float,
    gap_default: float,
    allow_beside: bool,
    allow_stack: bool,
    allow_rotation: bool,
) -> pd.DataFrame:
    """Packt die bereits zugewiesenen Einheiten je Pritsche stabil neu.

    Ziel:
    - Die globale Pritschen-Zuordnung bleibt erhalten.
    - Innerhalb jeder Pritsche liegt bei aufsteigender Sortierung die niedrigste
      Einheit oben. Dafür wird pro Pritsche der zugewiesene Block physisch in
      umgekehrter Reihenfolge aufgebaut, statt nachträglich nur die Z-Werte zu
      spiegeln.
    - X/Y der Lagen bleiben dadurch tragfähiger; weniger scheinbare Löcher unten
      und weniger Überschneidungen oben.
    """
    if loaded_try is None or loaded_try.empty or units_ordered is None or units_ordered.empty:
        return loaded_try

    repacked_frames: List[pd.DataFrame] = []
    unit_lookup = units_ordered.copy()
    unit_lookup['Einheit_ID'] = unit_lookup['Einheit_ID'].astype(str)

    for _, platform in trip_platforms.sort_values('Pritschen_Reihenfolge', kind='stable').iterrows():
        pname = str(platform.get('Pritsche', ''))
        assigned = loaded_try[loaded_try['Pritsche'].astype(str).eq(pname)].copy()
        if assigned.empty:
            continue
        assigned_ids = set(assigned['Einheit_ID'].dropna().astype(str).tolist())
        units_for_platform = unit_lookup[unit_lookup['Einheit_ID'].isin(assigned_ids)].copy()
        if units_for_platform.empty:
            continue

        # Globale Reihenfolge bleibt in units_for_platform enthalten. Physisch wird
        # von unten nach oben umgekehrt aufgebaut, damit die niedrigste Nummer oben liegt.
        units_reversed = units_for_platform.iloc[::-1].reset_index(drop=True)
        platform_df = pd.DataFrame([platform])
        rp, _ = create_loading_plan(
            units_reversed,
            platform_df,
            base_wood_height=base_default,
            layer_spacer_height=layer_default,
            gap_length=gap_default,
            allow_beside=allow_beside,
            allow_stack=allow_stack,
            allow_rotation=allow_rotation,
        )
        rp_loaded = rp[rp['Pritsche'] != 'NICHT VERLADEN'].copy() if rp is not None and not rp.empty else pd.DataFrame()
        rp_ids = set(rp_loaded.get('Einheit_ID', pd.Series(dtype=str)).dropna().astype(str).tolist())
        if assigned_ids.issubset(rp_ids):
            if 'Ebene' in rp_loaded.columns:
                rp_loaded['Ebene'] = rp_loaded['Ebene'].astype(str).apply(
                    lambda v: v if 'stabil neu gepackt' in v.lower() else f'{v} / stabil neu gepackt'
                )
            repacked_frames.append(rp_loaded)
        else:
            # Sicherheitsfallback: Wenn die umgekehrte Packung nicht passt, keine Einheiten verlieren.
            repacked_frames.append(assigned)

    if not repacked_frames:
        return loaded_try
    return pd.concat(repacked_frames, ignore_index=True)

def build_trip_platforms(pritschen_df: pd.DataFrame, fuhrenoption: str, fuhre_nr: int) -> pd.DataFrame:
    rows = pritschen_df[
        (pritschen_df['Fuhrenoption'].astype(str) == str(fuhrenoption)) &
        (pritschen_df['Freigabe'] == True)
    ].copy()
    if rows.empty:
        return rows
    rows = rows.sort_values('Pritschen_Reihenfolge', kind='stable').reset_index(drop=True)
    rows['Fuhre_Nr'] = fuhre_nr
    rows['Pritschenname'] = rows['Pritschenname'].astype(str)
    rows['Pritsche'] = rows.apply(lambda r: f"F{fuhre_nr:02d} {r['Pritschenname']}", axis=1)
    return rows


def _load_optional_flexible_variants():
    """Streamlit: beim Hot-Deploy eventuell veraltetes Modul automatisch neu laden.

    Die Zusatzfunktionen dürfen die bestehende Standardverladung nie
    unbenutzbar machen. Aufrufer fangen ImportError ab und verwenden
    dann den bisherigen Ladeplan.
    """
    import importlib

    module = importlib.import_module('verlade_varianten_flex')
    needed = ('calculate_flexible_loading', 'seitenbalance_kennzahl')
    if not all(callable(getattr(module, name, None)) for name in needed):
        module = importlib.reload(module)
    if not all(callable(getattr(module, name, None)) for name in needed):
        raise ImportError('Verlade-Zusatzmodul ist nicht vollständig geladen')
    return module


@with_compaction_budget
@traced_loading_run
def create_variant_a_loading_plan(
    sorted_parts: pd.DataFrame,
    options_df: pd.DataFrame,
    pritschen_df: pd.DataFrame,
    standards: Dict[str, Any],
    allow_beside: bool,
    allow_stack: bool,
    allow_rotation: bool,
    center_geometric: bool = True,
    max_fuhren: int = 50,
    use_bundles: bool = True,
    max_bundle_weight: float = 1000.0,
    bundle_spacer_height: float = 40.0,
    general_spacer_height: float = 0.0,
    same_height: bool = True,
    same_width: bool = False,
    same_quality: bool = False,
    same_profile: bool = False,
    label_attr: str = 'Bauteilnummer',
    same_attrs: Optional[List[str]] = None,
    bundle_order_flex_percent: float = 0.0,
    prevent_wide_on_narrow: bool = True,
    min_support_width_ratio: float = 0.80,
    max_unsupported_length_mm: float = 0.0,
    max_unsupported_side_mm: float = 0.0,
    max_unsupported_length_percent: float = 0.0,
    max_unsupported_side_percent: float = 0.0,
    prefer_length_before_stack: bool = False,
    fuhre_split_attr: str = '',
    fill_remainder_next_group: bool = False,
    prefer_stable_option: bool = True,
    enable_area_search: bool = False,
    prefer_support_quality: bool = True,
    enable_multilayer_compaction: bool = False,
    avoid_unnecessary_overhang: bool = False,
    flexible_lane_compare: bool = False,
    four_zone_compare: bool = False,
    dynamic_length_compare: bool = False,
    flexible_width_compare: bool = False,
    prefer_side_balance: bool = False,
    wide_integrated_compare: bool = False,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """V22: geprüfte Block-Suche pro Pritsche mit getrennter Sortier- und Anzeige-/Stapelrichtung.

    Neue Arbeitsweise:
    1. Bauteile werden global sortiert.
    2. Für jede Pritsche wird aus dem nächsten fortlaufenden Bauteilblock die maximale Menge gesucht.
    3. Erst dieser Pritschenblock wird zu Bunden gebildet.
    4. Bunde werden logisch von oben nach unten gebildet.
    5. Für die physische Platzierung wird die Bundfolge umgedreht: hohe Nummern unten, niedrige Nummern oben.

    Dadurch werden keine späteren Bauteile vorgezogen und keine global gebildeten Bunde über Pritschengrenzen gezogen.
    """
    if sorted_parts is None or sorted_parts.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame()
    if wide_integrated_compare:
        enable_area_search = True
        # Der Hauptlauf bleibt die sichere Referenz; der Vergleich prüft zusätzlich flexible Breiten.
        flexible_width_compare = bool(flexible_width_compare or prefer_length_before_stack)
    # Die optionale Mehrlagenoptimierung darf im Kompakt-Modus nicht auf einer
    # nur knapp mit 30 % gestützten Zwischenlösung aufbauen.  Sonst akzeptiert
    # die vorgelagerte atomare Suche eine Teilkaskade, bevor die vollständige
    # 3x2-Basis und das anschliessende 3+2-Fenster geprüft werden.  Der
    # Benutzerwert bleibt die gültige Mindestanforderung; für diesen optionalen
    # Optimierungsweg planen wir freiwillig mit mindestens 35 %.
    compaction_planning_support_ratio = _effective_multilayer_support_ratio(
        min_support_width_ratio,
        enable_multilayer_compaction,
    )

    enabled_options = options_df[options_df['Freigegeben'] == True].copy()
    enabled_options = enabled_options.sort_values('Priorität', kind='stable').reset_index(drop=True)

    remaining_parts = sorted_parts.copy().reset_index(drop=True)
    # Die Reihenfolgelockerung gehört fachlich ausschliesslich zur Bundlogik.
    # Im Einzelteilmodus bleibt die BVX-/Sortierreihenfolge unverändert.
    if not bool(use_bundles):
        bundle_order_flex_percent = 0.0

    # V94: Optionale Pritschen-/Fuhren-Grenze nach Attribut.
    # Wir gruppieren vor der Verladung nur dann, wenn ein gültiges Attribut gewählt ist.
    # Die eigentliche Bund-/Einzelteil-Logik bleibt unverändert.
    split_attr_clean = str(fuhre_split_attr or '').strip()
    if split_attr_clean in ['Aus', 'Keine'] or split_attr_clean not in remaining_parts.columns:
        split_attr_clean = ''
    if split_attr_clean:
        remaining_parts['_Fuhren_Trennung_Key'] = remaining_parts[split_attr_clean].apply(_format_label_value)
        group_order: List[str] = []
        for value in remaining_parts['_Fuhren_Trennung_Key'].tolist():
            key = _format_label_value(value)
            if key not in group_order:
                group_order.append(key)
        grouped_frames = [remaining_parts[remaining_parts['_Fuhren_Trennung_Key'].astype(str).eq(str(key))].copy() for key in group_order]
        remaining_parts = pd.concat(grouped_frames, ignore_index=True) if grouped_frames else remaining_parts

    all_placements: List[pd.DataFrame] = []
    # Nur Entwicklungsmodus: nachvollziehbare Ablehnungen der Blocksuche.
    # Diagnosen beeinflussen keine Platzierungsentscheidung.
    dynamic_rejections: List[Dict[str, Any]] = []
    all_summary: List[pd.DataFrame] = []
    all_platforms: List[pd.DataFrame] = []
    all_units: List[pd.DataFrame] = []
    fuhren_log: List[Dict[str, Any]] = []

    base_default = safe_number(standards.get('Standard_Kantholz_erste_Lage'), 80.0)
    layer_default = safe_number(standards.get('Standard_Einlage_zwischen_Lagen'), bundle_spacer_height)
    general_default = safe_number(standards.get('Standard_Einlage_allgemein'), general_spacer_height)
    gap_default = safe_number(standards.get('Längenversatz_je_Lage'), 100.0)

    def _make_part_label(row: pd.Series) -> str:
        return str(row.get(label_attr) or row.get('Bauteilnummer') or row.get('Name') or '')

    def _make_not_loaded_rows_from_parts(parts_block: pd.DataFrame, reason: str, unit_start: int) -> Tuple[pd.DataFrame, pd.DataFrame]:
        if parts_block is None or parts_block.empty:
            return pd.DataFrame(), pd.DataFrame()
        units = _build_units_for_part_block(parts_block, unit_start, block_name='NICHT VERLADEN')
        rows: List[Dict[str, Any]] = []
        for _, unit in units.iterrows():
            rows.append({
                'Fuhre_Nr': None,
                'Fuhrenoption': '',
                'Pritschenname': '',
                'Pritsche': 'NICHT VERLADEN',
                'Einheit_ID': unit['Einheit_ID'],
                'Typ': unit['Typ'],
                'Anzahl_Bauteile': int(unit['Anzahl_Bauteile']),
                'Bauteile': unit['Bauteile'],
                'Bauteile_Liste': unit.get('Bauteile_Liste', unit.get('Bauteile', '')),
                'Ansicht_Attribut': unit.get('Ansicht_Attribut', ''),
                'Ansicht_Label': unit.get('Ansicht_Label', unit.get('Einheit_ID', '')),
                'Ansicht_Liste': unit.get('Ansicht_Liste', unit.get('Ansicht_Label', '')),
                'Bund_Attribute': unit.get('Bund_Attribute', ''),
                'Einzellängen_mm': unit.get('Einzellängen_mm', ''),
                'Einzelbreiten_mm': unit.get('Einzelbreiten_mm', ''),
                'Einzelhöhen_mm': unit.get('Einzelhöhen_mm', ''),
                'Einlage_allgemein_mm': safe_number(unit.get('Einlage_allgemein_mm'), 0.0),
                'Bundeinlage_mm': safe_number(unit.get('Bundeinlage_mm'), 0.0),
                'X_mm': None,
                'Y_mm': None,
                'Z_mm': None,
                'Länge_mm': unit['Länge_mm'],
                'Breite_mm': unit['Breite_mm'],
                'Höhe_mm': unit['Höhe_mm'],
                'Drehung': None,
                'Ebene': reason,
                'Gewicht_kg': round(float(unit['Gewicht_kg']), 2),
            })
        return pd.DataFrame(rows), units

    def _prepare_trip_platforms(option_name: str, fuhre_nr: int) -> pd.DataFrame:
        trip_platforms = build_trip_platforms(pritschen_df, option_name, fuhre_nr)
        if trip_platforms.empty:
            return trip_platforms
        trip_platforms = trip_platforms.copy()
        trip_platforms['Kantholz_erste_Lage_mm'] = base_default
        trip_platforms['Einlage_zwischen_Lagen_mm'] = layer_default
        trip_platforms['Einlage_allgemein_mm'] = general_default
        return trip_platforms

    def _build_units_for_part_block(
        parts_block: pd.DataFrame, unit_start: int, block_name: str,
        trial_bundle_weight: Optional[float] = None,
        trial_match_dimensions: bool = False,
    ) -> pd.DataFrame:
        units = build_loading_units(
            parts_block,
            use_bundles=use_bundles,
            max_bundle_weight=(
                max_bundle_weight if trial_bundle_weight is None
                else float(trial_bundle_weight)
            ),
            bundle_spacer_height=bundle_spacer_height,
            general_spacer_height=general_spacer_height,
            same_height=same_height,
            same_width=same_width,
            same_quality=same_quality,
            same_profile=same_profile,
            label_attr=label_attr,
            same_attrs=(list(dict.fromkeys(list(same_attrs or []) +
                        ['Länge_mm', 'Breite_mm'])) if trial_match_dimensions else same_attrs),
        )
        if units is None or units.empty:
            return pd.DataFrame()
        units = units.copy().reset_index(drop=True)
        new_ids: List[str] = []
        for i, row in units.iterrows():
            prefix = 'B' if str(row.get('Typ', '')).strip() == 'Bund' else 'E'
            new_ids.append(f'{prefix}{unit_start + i:04d}')
        units['Einheit_ID'] = new_ids
        units['Pritschenblock'] = block_name
        units['Logische_Reihenfolge_im_Block'] = list(range(1, len(units) + 1))
        units['Bundbildung'] = 'V21 nach geprüftem Pritschenblock / von oben nach unten'
        if trial_match_dimensions:
            units['Bundbildung'] += ' / Massgleiche Bundfläche'
        return units

    def _loaded_block_unit_ids(placements: pd.DataFrame) -> List[str]:
        """Auflager gehören zur Geometrie, nicht zur logischen Blockmitgliedschaft."""
        real_loads = placements
        if 'Typ' in real_loads.columns:
            real_loads = real_loads[real_loads['Typ'].apply(_is_real_load_type_value)]
        return real_loads.get('Einheit_ID', pd.Series(dtype=str)).dropna().astype(str).tolist()

    def _longitudinal_diag_hit(diag: Optional[Dict[str, Any]], variant: str, reason: str) -> None:
        """Nur Diagnosezaehler, keine Aenderung der Platzierungsentscheidung."""
        if diag is None:
            return
        reasons = diag.setdefault(variant, {})
        reasons[reason] = int(reasons.get(reason, 0)) + 1

    def _longitudinal_reject_reason(
        state: Dict[str, Any], unit: pd.Series, x: float, y: float, z: float,
        length: float, width: float, height: float, weight: float,
    ) -> str:
        """Warum eine konkrete Position von can_place_stable abgelehnt wurde."""
        if state['total_weight'] + weight + state.get('Eigengewicht_Pritsche_kg', 0.0) > state['Max_Gewicht_kg']:
            return 'Gewicht'
        if x < -0.01 or x + length > state['Eff_Länge_mm'] + 0.01:
            return 'Länge / erlaubter Überhang'
        if y < -0.01 or y + width > state['Breite_mm'] + 0.01:
            return 'Breite'
        if z < -0.01 or z + height > state['Max_Höhe_mm'] + 0.01:
            return 'Höhe'
        if _blocked_by_runge(state, y, z, width):
            return 'Runge'
        if _collides_with_existing_real_load(state, x, y, z, length, width, height):
            return 'Kollision'
        return 'Auflage / freier Überstand (Stabilitätsprüfung)'

    def _try_two_longitudinal_stacks(
        physical_units: pd.DataFrame, platform_row: pd.Series,
        diagnostic: Optional[Dict[str, Any]] = None,
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """V132: zusätzliche, explizit geprüfte Verladung mit zwei Längsstapeln.

        Nur im optionalen Hintereinander-Vergleich. Jeder Bund bleibt ganz und
        die Reihenfolge innerhalb der beiden Stapel wird beibehalten.
        Die Positionsprüfung läuft über dieselben can_place_stable/commit_place
        Funktionen wie die bestehende Hauptverladung.
        """
        variant = 'Zwei Längsstapel'
        if not bool(prefer_length_before_stack) or not bool(allow_stack):
            _longitudinal_diag_hit(diagnostic, variant, 'Option deaktiviert')
            return pd.DataFrame(), pd.DataFrame()
        if physical_units is None or len(physical_units) < 3:
            _longitudinal_diag_hit(diagnostic, variant, 'Zu wenige Verladeeinheiten')
            return pd.DataFrame(), pd.DataFrame()
        deck_length = safe_number(platform_row.get('Länge_mm'), 0.0)
        deck_width = safe_number(platform_row.get('Breite_mm'), 0.0)
        deck_height = safe_number(platform_row.get('Max_Höhe_mm'), 0.0)
        deck_back = safe_number(platform_row.get('Überhang_hinten_mm'), 0.0)
        effective_length = (
            deck_length + deck_back
            + safe_number(platform_row.get('Überhang_vorne_mm'), 0.0)
        )
        base_z = safe_number(platform_row.get('Kantholz_erste_Lage_mm'), base_default)
        gap = max(0.0, float(gap_default))
        if deck_width <= 0 or deck_height <= base_z or effective_length <= 0:
            _longitudinal_diag_hit(diagnostic, variant, 'Ungültige Pritschenmasse')
            return pd.DataFrame(), pd.DataFrame()

        records = [row for _, row in physical_units.iterrows()]
        # Keine Mindestbreite: auch schmale Elemente/Bunde als zwei
        # mittige Längsstapel prüfen. Nullbreiten bleiben unzulässig.
        if any(
            safe_number(u.get('Länge_mm'), 0.0) <= 0.0
            or safe_number(u.get('Breite_mm'), 0.0) <= 0.0
            or safe_number(u.get('Breite_mm'), 0.0) > deck_width
            or safe_number(u.get('Höhe_mm'), 0.0) <= 0.0
            for u in records
        ):
            _longitudinal_diag_hit(diagnostic, variant, 'Bauteilabmessungen ausserhalb der Grenzen')
            return pd.DataFrame(), pd.DataFrame()
        if sum(safe_number(u.get('Gewicht_kg'), 0.0) for u in records) + safe_number(
            platform_row.get('Eigengewicht_Pritsche_kg'), 0.0
        ) > safe_number(platform_row.get('Max_Gewicht_kg'), 0.0) + 0.01:
            _longitudinal_diag_hit(diagnostic, variant, 'Gewicht')
            return pd.DataFrame(), pd.DataFrame()

        def spacer_between(prev: pd.Series, current: pd.Series) -> float:
            if str(prev.get('Typ', '')).strip() == 'Bund' or str(current.get('Typ', '')).strip() == 'Bund':
                return max(0.0, float(layer_default))
            return max(0.0, float(general_default))

        def stack_height(group: List[pd.Series]) -> float:
            height = base_z
            prev = None
            for item in group:
                if prev is not None:
                    height += spacer_between(prev, item)
                height += safe_number(item.get('Höhe_mm'), 0.0)
                prev = item
            return height

        splits = []
        for split in range(1, len(records)):
            a, b = records[:split], records[split:]
            length_a = max(safe_number(u.get('Länge_mm'), 0.0) for u in a)
            length_b = max(safe_number(u.get('Länge_mm'), 0.0) for u in b)
            span = length_a + gap + length_b
            if span > effective_length + 0.1:
                _longitudinal_diag_hit(diagnostic, variant, 'Gesamtlänge / Überhang')
                continue
            height_a, height_b = stack_height(a), stack_height(b)
            if max(height_a, height_b) > deck_height + 0.1:
                _longitudinal_diag_hit(diagnostic, variant, 'Ladehöhe')
                continue
            splits.append((abs(height_a - height_b), split, length_a, length_b, span))
        if not splits:
            _longitudinal_diag_hit(diagnostic, variant, 'Keine gültige Teilung nach Länge und Höhe')
            return pd.DataFrame(), pd.DataFrame()
        # Keine unbegrenzte Kombinatorik bei grossen Aufträgen.
        splits.sort(key=lambda item: (item[0], -min(item[1], len(records) - item[1])))
        selected_splits = splits[:12]
        center = deck_back + deck_length / 2.0
        best_score = None
        best_df = pd.DataFrame()
        best_summary = pd.DataFrame()

        for _balance, split, length_a, length_b, span in selected_splits:
            centered_start = center - span / 2.0
            max_start = effective_length - span
            starts = [
                centered_start, 0.0, deck_back,
                max(0.0, deck_back - 500.0),
                centered_start - 300.0, centered_start + 300.0,
            ]
            for raw_start in starts:
                start = round(min(max(0.0, raw_start), max_start), 1)
                state = init_platform_state(
                    platform_row, base_default, layer_default, gap_default
                )
                state['prevent_wide_on_narrow'] = bool(prevent_wide_on_narrow)
                state['min_support_width_ratio'] = max(
                    0.0, min(1.0, float(compaction_planning_support_ratio))
                )
                state['max_unsupported_length_mm'] = max(
                    0.0, float(max_unsupported_length_mm)
                )
                state['max_unsupported_side_mm'] = max(
                    0.0, float(max_unsupported_side_mm)
                )
                state['max_unsupported_length_percent'] = max(
                    0.0, float(max_unsupported_length_percent)
                )
                state['max_unsupported_side_percent'] = max(
                    0.0, float(max_unsupported_side_percent)
                )
                state['prefer_support_quality'] = bool(prefer_support_quality)
                ok = True
                for group, stack_x, stack_length in (
                    (records[:split], start, length_a),
                    (records[split:], start + length_a + gap, length_b),
                ):
                    z = base_z
                    previous = None
                    for unit in group:
                        if previous is not None:
                            z += spacer_between(previous, unit)
                        length = float(unit['Länge_mm'])
                        width = float(unit['Breite_mm'])
                        height = float(unit['Höhe_mm'])
                        weight = float(unit['Gewicht_kg'])
                        # Kürzere Bauteile innerhalb der eigenen Stapelbreite
                        # zentrieren; keine Verschiebung in den anderen Stapel.
                        x = round(stack_x + (stack_length - length) / 2.0, 1)
                        y = round((deck_width - width) / 2.0, 1)
                        if not can_place_stable(
                            state, unit, x, y, z, length, width, height, weight
                        ):
                            _longitudinal_diag_hit(diagnostic, variant, _longitudinal_reject_reason(
                                state, unit, x, y, z, length, width, height, weight
                            ))
                            ok = False
                            break
                        commit_place(
                            state, unit, x, y, z, length, width, height, 0,
                            'Zwei Längsstapel / hintereinander'
                        )
                        z += height
                        previous = unit
                    if not ok:
                        break
                if not ok:
                    continue
                candidate_df = pd.DataFrame(state['placements'])
                if candidate_df.empty:
                    continue
                candidate_platform = pd.DataFrame([platform_row])
                if not find_geometry_conflicts(candidate_df, candidate_platform).empty:
                    _longitudinal_diag_hit(diagnostic, variant, 'Kollision / Geometrie in Gesamtprüfung')
                    continue
                # Auch die komplette Auflagekette nachweisen, nicht nur jeden
                # einzelnen Kandidaten beim schrittweisen Platzieren prüfen.
                if not _pinned_manual_support_chain_issues(
                    candidate_df, candidate_platform
                ).empty:
                    _longitudinal_diag_hit(diagnostic, variant, 'Auflagekette nicht nachgewiesen')
                    continue
                center_metrics = _load_center_of_gravity_values_for_platform(
                    candidate_df, platform_row
                )
                sp_deviation = abs(safe_number(
                    center_metrics.get('Schwerpunkt_Abstand_X_mm'), 0.0
                ))
                used_height = max(
                    safe_number(row.get('Z_mm'), 0.0)
                    + safe_number(row.get('Höhe_mm'), 0.0)
                    for _, row in candidate_df.iterrows()
                )
                score = (
                    sp_deviation * 10.0
                    + abs(stack_height(records[:split]) - stack_height(records[split:]))
                    + max(0.0, used_height - deck_height) * 100000.0
                )
                if best_score is None or score < best_score:
                    best_score = score
                    best_df = candidate_df
                    best_summary = recompute_summary_from_placements(
                        candidate_df, candidate_platform
                    )
        _longitudinal_diag_hit(diagnostic, variant,
            'Gültige Variante gefunden' if not best_df.empty else 'Keine Position besteht alle Prüfungen')
        return best_df, best_summary

    def _try_bridged_longitudinal_stacks(
        physical_units: pd.DataFrame, platform_row: pd.Series,
        diagnostic: Optional[Dict[str, Any]] = None,
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """V134: geordnete Laengsstapel mit durchgehenden langen Zwischenlagen.

        Die physische (umgekehrte) Attributfolge wird nie umsortiert.
        Kurze, aufeinanderfolgende Teile werden auf zwei Laengsspuren aufgeteilt.
        Eine lange Zwischenlage verbindet beide Spuren nur bei gemeinsamem
        Auflageniveau und nach vollstaendiger Kontakt-/Auflagepruefung.
        Ungueltige Kandidaten werden verworfen; die bisherige Automatik bleibt.
        """
        variant = 'Lange Brückenlagen'
        if not bool(prefer_length_before_stack) or not bool(allow_stack):
            _longitudinal_diag_hit(diagnostic, variant, 'Option deaktiviert')
            return pd.DataFrame(), pd.DataFrame()
        if physical_units is None or len(physical_units) < 3:
            _longitudinal_diag_hit(diagnostic, variant, 'Zu wenige Verladeeinheiten')
            return pd.DataFrame(), pd.DataFrame()
        deck_len = safe_number(platform_row.get('Länge_mm'), 0.0)
        deck_width = safe_number(platform_row.get('Breite_mm'), 0.0)
        deck_back = safe_number(platform_row.get('Überhang_hinten_mm'), 0.0)
        deck_eff = deck_len + deck_back + safe_number(platform_row.get('Überhang_vorne_mm'), 0.0)
        deck_height = safe_number(platform_row.get('Max_Höhe_mm'), 0.0)
        base_z = safe_number(platform_row.get('Kantholz_erste_Lage_mm'), base_default)
        gap = max(0.0, float(gap_default))
        if deck_len <= 0 or deck_width <= 0 or deck_height <= base_z:
            _longitudinal_diag_hit(diagnostic, variant, 'Ungültige Pritschenmasse')
            return pd.DataFrame(), pd.DataFrame()

        records = [r for _, r in physical_units.iterrows()]
        lengths = [safe_number(r.get('Länge_mm'), 0.0) for r in records]
        if any(
            le <= 0 or le > deck_eff or
            safe_number(r.get('Breite_mm'), 0.0) <= 0 or
            safe_number(r.get('Breite_mm'), 0.0) > deck_width or
            safe_number(r.get('Höhe_mm'), 0.0) <= 0
            for le, r in zip(lengths, records)
        ):
            _longitudinal_diag_hit(diagnostic, variant, 'Bauteilabmessungen ausserhalb der Grenzen')
            return pd.DataFrame(), pd.DataFrame()
        if sum(safe_number(r.get('Gewicht_kg'), 0.0) for r in records) + safe_number(
            platform_row.get('Eigengewicht_Pritsche_kg'), 0.0
        ) > safe_number(platform_row.get('Max_Gewicht_kg'), 0.0) + 0.01:
            _longitudinal_diag_hit(diagnostic, variant, 'Gewicht')
            return pd.DataFrame(), pd.DataFrame()

        # 8-m-Teile bei 7.6-m-Pritschen sind durchgehende Lagen;
        # 4-m-Teile koennen zwei Laengsstapel bilden.
        bridge_threshold = max(deck_len * 0.80, min(lengths) * 1.50)
        phases: List[Tuple[str, Any]] = []
        short_run: List[pd.Series] = []
        for row, length in zip(records, lengths):
            if length >= bridge_threshold:
                if short_run:
                    phases.append(('short', short_run))
                    short_run = []
                phases.append(('bridge', row))
            else:
                short_run.append(row)
        if short_run:
            phases.append(('short', short_run))
        if not any(kind == 'bridge' for kind, _ in phases):
            _longitudinal_diag_hit(diagnostic, variant, 'Keine langen Zwischenlagen vorhanden')
            return pd.DataFrame(), pd.DataFrame()
        if not any(kind == 'short' and len(items) >= 2 for kind, items in phases):
            _longitudinal_diag_hit(diagnostic, variant, 'Keine passende Kurzteilgruppe zwischen langen Lagen')
            return pd.DataFrame(), pd.DataFrame()

        def layer_gap(lower: Optional[pd.Series], upper: pd.Series) -> float:
            if lower is None:
                return 0.0
            if (str(lower.get('Typ', '')).strip() == 'Bund'
                    or str(upper.get('Typ', '')).strip() == 'Bund'):
                return max(0.0, float(layer_default))
            return max(0.0, float(general_default))

        def group_height(items: List[pd.Series]) -> float:
            z = 0.0
            last = None
            for item in items:
                z += layer_gap(last, item) + safe_number(item.get('Höhe_mm'), 0.0)
                last = item
            return z

        # Nur wenige ausgeglichene, fortlaufende Teilungen je Kurzteil-Block
        # ausprobieren. Die Reihenfolge innerhalb jeder Gruppe bleibt erhalten.
        patterns: List[List[Tuple[str, Any]]] = [[]]
        for kind, content in phases:
            if kind == 'bridge':
                patterns = [p + [('bridge', content)] for p in patterns]
                continue
            n = len(content)
            if n < 2:
                splits = [n]  # kurzer Einzelteil-Block bleibt in Spur A
            else:
                splits = sorted(
                    range(1, n),
                    key=lambda i: (
                        abs(group_height(content[:i]) - group_height(content[i:])),
                        abs(i - n / 2.0),
                    ),
                )[:3]
            patterns = [
                p + [('short', (content[:split], content[split:]))]
                for p in patterns for split in splits
            ][:16]

        best_rows = pd.DataFrame()
        best_summary = pd.DataFrame()
        best_score = None
        platform_df = pd.DataFrame([platform_row])
        for pattern in patterns[:16]:
            left_len = max(
                [safe_number(r.get('Länge_mm'), 0.0)
                 for kind, parts in pattern if kind == 'short' for r in parts[0]]
                or [0.0]
            )
            right_len = max(
                [safe_number(r.get('Länge_mm'), 0.0)
                 for kind, parts in pattern if kind == 'short' for r in parts[1]]
                or [0.0]
            )
            max_bridge = max(
                [safe_number(r.get('Länge_mm'), 0.0)
                 for kind, r in pattern if kind == 'bridge'] or [0.0]
            )
            if left_len <= 0 or right_len <= 0:
                _longitudinal_diag_hit(diagnostic, variant, 'Zwei Längsstapel nicht bildbar')
                continue
            pair_span = left_len + gap + right_len
            span = max(pair_span, max_bridge)
            if span > deck_eff + 0.1:
                _longitudinal_diag_hit(diagnostic, variant, 'Gesamtlänge / Überhang')
                continue
            physical_center = deck_back + deck_len / 2.0
            for raw_start in (
                physical_center - span / 2.0,
                deck_back - max(0.0, span - deck_len) / 2.0,
                0.0,
                deck_back,
            ):
                start = min(max(0.0, raw_start), max(0.0, deck_eff - span))
                left_x = start + (span - pair_span) / 2.0
                right_x = left_x + left_len + gap
                state = init_platform_state(
                    platform_row, base_default, layer_default, gap_default
                )
                state['prevent_wide_on_narrow'] = bool(prevent_wide_on_narrow)
                state['min_support_width_ratio'] = float(compaction_planning_support_ratio)
                state['max_unsupported_length_mm'] = float(max_unsupported_length_mm)
                state['max_unsupported_side_mm'] = float(max_unsupported_side_mm)
                state['max_unsupported_length_percent'] = float(max_unsupported_length_percent)
                state['max_unsupported_side_percent'] = float(max_unsupported_side_percent)
                state['prefer_support_quality'] = bool(prefer_support_quality)
                top = [base_z, base_z]
                previous: List[Optional[pd.Series]] = [None, None]
                ok = True

                def put(unit: pd.Series, x: float, z: float) -> bool:
                    length = float(unit['Länge_mm'])
                    width = float(unit['Breite_mm'])
                    height = float(unit['Höhe_mm'])
                    weight = float(unit['Gewicht_kg'])
                    y = (deck_width - width) / 2.0
                    if not can_place_stable(
                        state, unit, x, y, z, length, width, height, weight
                    ):
                        _longitudinal_diag_hit(diagnostic, variant, _longitudinal_reject_reason(
                            state, unit, x, y, z, length, width, height, weight
                        ))
                        return False
                    commit_place(
                        state, unit, x, y, z, length, width, height,
                        0, 'Geordnete Laengsstapel / Brueckenlage'
                    )
                    return True

                for kind, content in pattern:
                    if kind == 'short':
                        for col, group in enumerate(content):
                            x0 = left_x if col == 0 else right_x
                            lmax = left_len if col == 0 else right_len
                            for item in group:
                                z = top[col] + layer_gap(previous[col], item)
                                x = x0 + (lmax - float(item['Länge_mm'])) / 2.0
                                if not put(item, round(x, 1), round(z, 1)):
                                    ok = False
                                    break
                                top[col] = z + float(item['Höhe_mm'])
                                previous[col] = item
                            if not ok:
                                break
                    else:
                        long_item = content
                        # Keine frei schwebende Bruecke: beide Stapel muessen
                        # auf demselben Niveau stehen. Sonst zurueck zur
                        # bisherigen Verladelogik, nicht "passend" rechnen.
                        z_left = top[0] + layer_gap(previous[0], long_item)
                        z_right = top[1] + layer_gap(previous[1], long_item)
                        if abs(z_left - z_right) > 1.0:
                            _longitudinal_diag_hit(diagnostic, variant, 'Brückenauflager nicht auf gleicher Höhe')
                            ok = False
                        else:
                            long_length = float(long_item['Länge_mm'])
                            x = start + (span - long_length) / 2.0
                            # Lange Einheit muss mit beiden Laengsspur-
                            # Auflagen ueberlappen, sofern diese existieren.
                            if previous[0] is not None and previous[1] is not None:
                                overlap_a = max(0.0, min(x + long_length, left_x + left_len) - max(x, left_x))
                                overlap_b = max(0.0, min(x + long_length, right_x + right_len) - max(x, right_x))
                                if min(overlap_a, overlap_b) < 0.20 * min(left_len, right_len):
                                    _longitudinal_diag_hit(diagnostic, variant, 'Zu wenig Überdeckung auf beiden Stapeln')
                                    ok = False
                            if ok and not put(long_item, round(x, 1), round(z_left, 1)):
                                ok = False
                            if ok:
                                new_top = z_left + float(long_item['Höhe_mm'])
                                top = [new_top, new_top]
                                previous = [long_item, long_item]
                    if not ok or max(top) > deck_height + 0.1:
                        if ok:
                            _longitudinal_diag_hit(diagnostic, variant, 'Ladehöhe')
                        ok = False
                        break
                if not ok:
                    continue
                candidate = pd.DataFrame(state['placements'])
                if candidate.empty or not find_geometry_conflicts(candidate, platform_df).empty:
                    _longitudinal_diag_hit(diagnostic, variant, 'Kollision / Geometrie in Gesamtprüfung')
                    continue
                if not _pinned_manual_support_chain_issues(candidate, platform_df).empty:
                    _longitudinal_diag_hit(diagnostic, variant, 'Auflagekette nicht nachgewiesen')
                    continue
                if not _pinned_manual_physical_conflicts(candidate).empty:
                    _longitudinal_diag_hit(diagnostic, variant, 'Physische Kollision')
                    continue
                cog = _load_center_of_gravity_values_for_platform(candidate, platform_row)
                sp = abs(safe_number(cog.get('Schwerpunkt_Abstand_X_mm'), 0.0))
                # Gesamtbild: Schwerpunkt, keine uebertriebene Auskragung,
                # ausgeglichene Saeulen und niedrige Stapel.
                real = candidate[candidate['Typ'].apply(_is_real_load_type_value)]
                rear = max(0.0, deck_back - float(real['X_mm'].min()))
                front = max(
                    0.0,
                    float((real['X_mm'] + real['Länge_mm']).max()) - (deck_back + deck_len),
                )
                score = sp * 10.0 + (rear + front) * 0.3 + abs(top[0] - top[1]) * 0.1
                if best_score is None or score < best_score:
                    best_score = score
                    best_rows = candidate
                    best_summary = recompute_summary_from_placements(candidate, platform_df)
        _longitudinal_diag_hit(diagnostic, variant,
            'Gültige Variante gefunden' if not best_rows.empty else 'Keine Position besteht alle Prüfungen')
        return best_rows, best_summary

    def _pack_block_units_on_platform(block_units_top: pd.DataFrame, platform_row: pd.Series, exact_count: bool = False) -> Tuple[bool, pd.DataFrame, pd.DataFrame]:
        if block_units_top is None or block_units_top.empty:
            return False, pd.DataFrame(), pd.DataFrame()
        platform_df = pd.DataFrame([platform_row]).reset_index(drop=True)
        # Wichtig: logisch ist block_units_top oben -> unten. Physisch wird unten begonnen.
        physical_order = block_units_top.iloc[::-1].copy().reset_index(drop=True)
        # Eigenständige Entwicklung: variable Anzahl Längsstapel auf zwei
        # Breitenbahnen. Kein Eingriff in den gesicherten Vier-Zonen-Modus.
        if dynamic_length_compare:
            from loading_dynamic_length import calculate_dynamic_longitudinal
            dynamic, dynamic_summary, dynamic_reason = calculate_dynamic_longitudinal(
                physical_order, platform_row,
                init_platform_state=init_platform_state,
                can_place_stable=can_place_stable,
                commit_place=commit_place,
                find_geometry_conflicts=find_geometry_conflicts,
                support_chain_issues=_pinned_manual_support_chain_issues,
                physical_conflicts=_pinned_manual_physical_conflicts,
                recompute_summary=recompute_summary_from_placements,
                base_default=base_default,
                layer_default=layer_default,
                gap_default=gap_default,
                min_support_ratio=compaction_planning_support_ratio,
                prevent_wide_on_narrow=prevent_wide_on_narrow,
                max_unsupported_length_mm=max_unsupported_length_mm,
                max_unsupported_side_mm=max_unsupported_side_mm,
                max_unsupported_length_percent=max_unsupported_length_percent,
                max_unsupported_side_percent=max_unsupported_side_percent,
            )
            # Optional existing UI control: Bund-Reihenfolge lockern %.
            # Previously dynamic loading ignored this setting completely.
            # With a positive percentage compare the proven standard
            # bundle-window search against the new dynamic bundle result,
            # using WHOLE bundles only. Never reorder individual parts or
            # skip the original unload-order and physical checks.
            if (
                bool(use_bundles)
                and float(bundle_order_flex_percent or 0.) > 0.
                and block_units_top['Typ'].astype(str).eq('Bund').any()
            ):
                alternative, _ = create_loading_plan(
                    physical_order, platform_df,
                    base_wood_height=base_default,
                    layer_spacer_height=layer_default,
                    gap_length=gap_default,
                    allow_beside=allow_beside,
                    allow_stack=allow_stack,
                    allow_rotation=allow_rotation,
                    bundle_order_flex_percent=bundle_order_flex_percent,
                    prevent_wide_on_narrow=prevent_wide_on_narrow,
                    min_support_width_ratio=compaction_planning_support_ratio,
                    max_unsupported_length_mm=max_unsupported_length_mm,
                    max_unsupported_side_mm=max_unsupported_side_mm,
                    max_unsupported_length_percent=max_unsupported_length_percent,
                    max_unsupported_side_percent=max_unsupported_side_percent,
                    prefer_length_before_stack=prefer_length_before_stack,
                    prefer_support_quality=prefer_support_quality,
                )
                expected_ids = sorted(
                    block_units_top['Einheit_ID'].astype(str).tolist()
                )
                # Original *physical* ranks: the optional search may move
                # bundles sideways but never bury an earlier-unload bundle.
                from loading_shelf_search import _respects_order
                original_ranks = {
                    str(u['Einheit_ID']): index
                    for index, (_, u) in enumerate(physical_order.iterrows())
                }
                alternative_real = (
                    alternative[alternative['Typ'].apply(_is_real_load_type_value)]
                    if alternative is not None and not alternative.empty
                    else pd.DataFrame()
                )
                alternative_safe = (
                    not alternative_real.empty
                    and sorted(_loaded_block_unit_ids(alternative_real)) == expected_ids
                    and _respects_order(alternative_real, original_ranks)
                    and _loading_platform_geometry_safe(alternative, platform_row)
                    and _pinned_manual_support_chain_issues(
                        alternative, platform_df
                    ).empty
                    and _pinned_manual_physical_conflicts(alternative).empty
                )
                dynamic_safe = (
                    not dynamic.empty
                    and sorted(_loaded_block_unit_ids(dynamic)) == expected_ids
                    and _loading_platform_geometry_safe(dynamic, platform_row)
                )
                def _bundle_layout_key(rows):
                    quality = _loading_layout_quality(rows, platform_row)
                    return (len(compute_loading_warnings(rows, platform_df)),
                            quality['height_mm'], quality['score'])

                if alternative_safe and (
                    not dynamic_safe
                    or _bundle_layout_key(alternative) < _bundle_layout_key(dynamic)
                ):
                    dynamic = alternative
                    dynamic_summary = recompute_summary_from_placements(
                        dynamic, platform_df
                    )
                    dynamic_reason = (
                        'Bund-Reihenfolge lockern '
                        f'{float(bundle_order_flex_percent):g} %: '
                        'geprüfte Bundfenster-Variante übernommen'
                    )
            reason = ''
            if dynamic.empty:
                reason = str(dynamic_reason)
            elif not _loading_platform_geometry_safe(dynamic, platform_row):
                reason = 'Sicherheits-Nachprüfung: Auflage/Geometrie/Kollision'
            elif sorted(_loaded_block_unit_ids(dynamic)) != sorted(
                block_units_top['Einheit_ID'].astype(str).tolist()
            ):
                reason = 'Block enthält nicht alle Verladeeinheiten'
            if reason:
                # Für den Diagnose-Export genügen die letzten Fehlversuche je
                # Pritsche; niemals ungeprüft als Erfolg übernehmen.
                if len(dynamic_rejections) < 500:
                    dynamic_rejections.append({
                        'Fuhrenoption': str(platform_row.get('Fuhrenoption', '')),
                        'Pritsche': str(platform_row.get('Pritschenname', platform_row.get('Pritsche', ''))),
                        'Bauteile im Versuch': int(len(block_units_top)),
                        'Ablehnungsgrund': reason,
                    })
                return False, pd.DataFrame(), pd.DataFrame()
            dynamic['Ebene'] = dynamic['Ebene'].astype(str).apply(
                lambda value: value if 'Dynamische Längsverladung' in value
                else f'{value} / Dynamische Längsverladung'
            )
            dynamic.attrs['longitudinal_diagnostic'] = {
                'Entscheidung': dynamic_reason
            }
            return True, dynamic, dynamic_summary

        # Separater Algorithmus: keine Standard-Verladung, keine flexible
        # Vergleichssuche, keine Bewertungsentscheidung und kein stiller
        # Rueckfall auf die alte Turmverladung.
        if four_zone_compare:
            from loading_four_zone_independent import calculate_four_zone_independent
            independent, independent_summary, independent_reason = calculate_four_zone_independent(
                physical_order, platform_row,
                init_platform_state=init_platform_state,
                can_place_stable=can_place_stable,
                commit_place=commit_place,
                find_geometry_conflicts=find_geometry_conflicts,
                support_chain_issues=_pinned_manual_support_chain_issues,
                physical_conflicts=_pinned_manual_physical_conflicts,
                recompute_summary=recompute_summary_from_placements,
                load_quality=_loading_layout_quality,
                base_default=base_default, layer_default=layer_default,
                gap_default=gap_default,
                min_support_ratio=compaction_planning_support_ratio,
                prefer_support_quality=True,
                prevent_wide_on_narrow=prevent_wide_on_narrow,
                max_unsupported_length_mm=max_unsupported_length_mm,
                max_unsupported_side_mm=max_unsupported_side_mm,
                max_unsupported_length_percent=max_unsupported_length_percent,
                max_unsupported_side_percent=max_unsupported_side_percent,
            )
            if independent.empty or not _loading_platform_geometry_safe(independent, platform_row):
                return False, pd.DataFrame(), pd.DataFrame()
            expected_ids = sorted(block_units_top['Einheit_ID'].astype(str).tolist())
            if sorted(_loaded_block_unit_ids(independent)) != expected_ids:
                return False, pd.DataFrame(), pd.DataFrame()
            independent['Ebene'] = independent['Ebene'].astype(str).apply(
                lambda v: v if 'Vier-Zonen eigenständig' in v
                else f'{v} / Vier-Zonen eigenständig'
            )
            independent.attrs['longitudinal_diagnostic'] = {
                'Entscheidung': independent_reason
            }
            return True, independent, independent_summary

        area_fallback = pd.DataFrame()
        if enable_area_search and allow_beside:
            from loading_area_search import pack_area_units, _metrics as area_metrics

            def area_state():
                state = init_platform_state(platform_row, base_default, layer_default, gap_default)
                state.update(
                    area_allow_stack=allow_stack,
                    prevent_wide_on_narrow=prevent_wide_on_narrow,
                    min_support_width_ratio=compaction_planning_support_ratio,
                    max_unsupported_length_mm=max_unsupported_length_mm,
                    max_unsupported_side_mm=max_unsupported_side_mm,
                    max_unsupported_length_percent=max_unsupported_length_percent,
                    max_unsupported_side_percent=max_unsupported_side_percent,
                    prefer_support_quality=prefer_support_quality,
                )
                return state

            def area_valid(candidate):
                return (find_geometry_conflicts(candidate, platform_df).empty
                        and _pinned_manual_support_chain_issues(candidate, platform_df).empty
                        and _pinned_manual_physical_conflicts(candidate).empty
                        and (not wide_integrated_compare or not resultant_issues(candidate, platform_row))
                        and (not (wide_integrated_compare and exact_count and not use_bundles)
                             or compute_loading_warnings(candidate, platform_df).empty))

            def area_place(state, unit, x, y, z, l, w, h, mass):
                return can_place_stable(state, unit, x, y, z, l, w, h, mass) and (
                    not wide_integrated_compare or candidate_resultant_ok(state, unit, x, y, z, l, w, h, mass))

            area = pack_area_units(
                block_units_top, platform_row, make_state=area_state,
                can_place=area_place, commit=commit_place, validate=area_valid,
                # The wide mode must not split a complete PB merely because
                # a 39-member single-deck capacity search hits the old 2 s
                # wall-clock limit. Scale only this mode's single-piece budget.
                seconds=(min(14., max(6., .35*len(block_units_top))) if
                         wide_integrated_compare and exact_count and not use_bundles else
                         min(8., max(2., .20*len(block_units_top))) if
                         wide_integrated_compare and not use_bundles and len(block_units_top)>=20 else 2.),
                exact_rounded_weights=wide_integrated_compare,
                prefer_seeded_pairs=bool(wide_integrated_compare and exact_count and not use_bundles),
            )
            if not area.empty:
                if (wide_integrated_compare and area_metrics(area, platform_row)['x']
                        > float(platform_row['Länge_mm'])*.02
                        and not (exact_count and not use_bundles
                                 and compute_loading_warnings(area, platform_df).empty)):
                    # Keep a complete checked area layout as capacity fallback;
                    # first compare a possibly better-centred ordered solution.
                    area_fallback = area
                else:
                    return True, area, recompute_summary_from_placements(area, platform_df)
        placements_try, _summary_try = create_loading_plan(
            physical_order,
            platform_df,
            base_wood_height=base_default,
            layer_spacer_height=layer_default,
            gap_length=gap_default,
            allow_beside=allow_beside,
            allow_stack=allow_stack,
            allow_rotation=allow_rotation,
            bundle_order_flex_percent=bundle_order_flex_percent,
            prevent_wide_on_narrow=prevent_wide_on_narrow,
            min_support_width_ratio=compaction_planning_support_ratio,
            max_unsupported_length_mm=max_unsupported_length_mm,
            max_unsupported_side_mm=max_unsupported_side_mm,
            max_unsupported_length_percent=max_unsupported_length_percent,
            max_unsupported_side_percent=max_unsupported_side_percent,
            prefer_length_before_stack=prefer_length_before_stack,
            prefer_support_quality=prefer_support_quality,
        )
        if placements_try is None or placements_try.empty:
            if not area_fallback.empty:
                return True, area_fallback, recompute_summary_from_placements(area_fallback, platform_df)
            return False, pd.DataFrame(), pd.DataFrame()
        loaded = placements_try[placements_try['Pritsche'] != 'NICHT VERLADEN'].copy()
        wanted_ids = block_units_top['Einheit_ID'].astype(str).tolist()
        loaded_ids = _loaded_block_unit_ids(loaded)
        # Nur Diagnose sammeln; die Packentscheidung bleibt unveraendert.
        longitudinal_diag: Dict[str, Any] = {'Entscheidung': 'Standardverladung'}
        if bool(prefer_length_before_stack):
            two_stacks, two_stack_summary = _try_two_longitudinal_stacks(
                physical_order, platform_row, diagnostic=longitudinal_diag
            )
            bridge_stacks, bridge_summary = _try_bridged_longitudinal_stacks(
                physical_order, platform_row, diagnostic=longitudinal_diag
            )
            checked_options = []
            for variant_name, alternative_rows, alternative_summary in (
                ('Zwei Längsstapel', two_stacks, two_stack_summary),
                ('Lange Brückenlagen', bridge_stacks, bridge_summary),
            ):
                if alternative_rows is None or alternative_rows.empty:
                    continue
                if set(_loaded_block_unit_ids(alternative_rows)) != set(wanted_ids):
                    _longitudinal_diag_hit(longitudinal_diag, variant_name, 'Nicht alle Verladeeinheiten enthalten')
                    continue
                candidate_platform = pd.DataFrame([platform_row])
                if not find_geometry_conflicts(alternative_rows, candidate_platform).empty:
                    _longitudinal_diag_hit(longitudinal_diag, variant_name, 'Kollision / Geometrie in Gesamtprüfung')
                    continue
                if not _pinned_manual_support_chain_issues(alternative_rows, candidate_platform).empty:
                    _longitudinal_diag_hit(longitudinal_diag, variant_name, 'Auflagekette nicht nachgewiesen')
                    continue
                if not _pinned_manual_physical_conflicts(alternative_rows).empty:
                    _longitudinal_diag_hit(longitudinal_diag, variant_name, 'Physische Kollision')
                    continue
                checked_options.append((alternative_rows, alternative_summary, variant_name))

            # Der fertige Pritschenplan muss besser sein, nicht nur eine
            # hypothetische Zwischenposition. Schwerpunkt, tatsaechlicher
            # Ueberhang, Stapelhoehe und X-Ausrichtung werden gemeinsam
            # bewertet. Auflage/Kollision sind bereits harte Ausschlusskriterien.
            if checked_options:
                checked_options.sort(
                    key=lambda option: _loading_layout_quality(
                        option[0], platform_row
                    )['score']
                )
                default_is_complete = sorted(wanted_ids) == sorted(loaded_ids)
                default_quality = _loading_layout_quality(loaded, platform_row)
                chosen_option = None
                for candidate_rows, candidate_summary, candidate_variant in checked_options:
                    candidate_quality = _loading_layout_quality(candidate_rows, platform_row)
                    no_regression = (
                        candidate_quality['sp_mm'] <= default_quality['sp_mm'] + 1.0
                        and candidate_quality['overhang_mm'] <= default_quality['overhang_mm'] + 1.0
                        and candidate_quality['height_mm'] <= default_quality['height_mm'] + 1.0
                    )
                    better = candidate_quality['score'] < default_quality['score'] - 1.0
                    if not default_is_complete or (no_regression and better):
                        chosen_option = (
                            candidate_rows, candidate_summary, candidate_variant,
                            candidate_quality,
                        )
                        break
                if chosen_option is not None:
                    loaded, _summary_try, variant, quality = chosen_option
                    loaded_ids = _loaded_block_unit_ids(loaded)
                    longitudinal_diag['Entscheidung'] = (
                        f"{variant} übernommen (SP {quality['sp_mm']:.0f} mm, "
                        f"Überhang {quality['overhang_mm']:.0f} mm)"
                    )
                else:
                    longitudinal_diag['Entscheidung'] = (
                        'Standard behalten: keine nach Schwerpunkt, Überhang und '
                        'Stapelaufbau bessere Variante'
                    )
            else:
                longitudinal_diag['Entscheidung'] = 'Standard behalten: keine vollständig gültige geordnete Variante'
        # Zusätzliche Suchwege bleiben von Standard und bisherigen Längsstapeln getrennt.
        if flexible_lane_compare or four_zone_compare or flexible_width_compare or prefer_side_balance:
            try:
                flex_module = _load_optional_flexible_variants()
            except (ImportError, AttributeError) as exc:
                # Optionale Varianten abschalten, Standardverladung bleibt nutzbar.
                longitudinal_diag['Entscheidung'] = (
                    'Zusatzoptimierung nicht verfügbar; Standardverladung beibehalten'
                )
                _longitudinal_diag_hit(
                    longitudinal_diag, 'Flexible Verladung', 'Import des Zusatzmoduls fehlgeschlagen'
                )
                flex_module = None
            if flex_module is not None:
                flex_rows, _flex_sum, flex_reason = flex_module.calculate_flexible_loading(
                    physical_order, platform_row,
                    two_lane=bool(flexible_lane_compare or four_zone_compare),
                    four_zone_compare=bool(four_zone_compare),
                    flexible_width=bool(flexible_width_compare or prefer_side_balance),
                    init_platform_state=init_platform_state,
                    can_place_stable=can_place_stable,
                    commit_place=commit_place,
                    find_geometry_conflicts=find_geometry_conflicts,
                    support_chain_issues=_pinned_manual_support_chain_issues,
                    physical_conflicts=_pinned_manual_physical_conflicts,
                    recompute_summary=recompute_summary_from_placements,
                    load_quality=_loading_layout_quality,
                    base_default=base_default, layer_default=layer_default,
                    general_default=general_default, gap_default=gap_default,
                    prevent_wide_on_narrow=prevent_wide_on_narrow,
                    min_support_ratio=compaction_planning_support_ratio,
                    max_unsupported_length_mm=max_unsupported_length_mm,
                    max_unsupported_side_mm=max_unsupported_side_mm,
                    max_unsupported_length_percent=max_unsupported_length_percent,
                    max_unsupported_side_percent=max_unsupported_side_percent,
                    prefer_support_quality=prefer_support_quality,
                    allow_stack=allow_stack,
                    allow_beside=allow_beside,
                    prefer_side_balance=prefer_side_balance,
                )
                if not flex_rows.empty and sorted(_loaded_block_unit_ids(flex_rows)) == sorted(wanted_ids):
                    flex_q = _loading_layout_quality(flex_rows, platform_row)
                    base_q = _loading_layout_quality(loaded, platform_row)
                    no_regression = (
                        flex_q['sp_mm'] <= base_q['sp_mm'] + 1.0
                        and flex_q['overhang_mm'] <= base_q['overhang_mm'] + 1.0
                        and flex_q['height_mm'] <= base_q['height_mm'] + 1.0
                    )
                    better_side_balance = (
                        bool(prefer_side_balance)
                        and flex_module.seitenbalance_kennzahl(flex_rows, platform_row)
                            + 30.0 < flex_module.seitenbalance_kennzahl(loaded, platform_row)
                        and flex_q['sp_mm'] <= base_q['sp_mm'] + 1.0
                        and flex_q['overhang_mm'] <= base_q['overhang_mm'] + 1.0
                        and flex_q['height_mm'] <= base_q['height_mm'] + 1.0
                    )
                    # Mehr echte Stellplätze vorne/hinten auf BEIDEN Seiten
                    # dürfen auch bei nahezu gleicher SP-Lage gewinnen.
                    base_pairs = flex_module.laengspaare_je_seite(loaded, platform_row)
                    flex_pairs = flex_module.laengspaare_je_seite(flex_rows, platform_row)
                    better_four_zone = (
                        bool(four_zone_compare)
                        and flex_pairs == 2
                        and flex_pairs > base_pairs
                        and flex_q['sp_mm'] <= base_q['sp_mm'] + 50.0
                        and flex_q['overhang_mm'] <= base_q['overhang_mm'] + 1.0
                        and flex_q['height_mm'] <= base_q['height_mm'] + 1.0
                    )
                    if sorted(_loaded_block_unit_ids(loaded)) != sorted(wanted_ids) or (
                        (no_regression and (flex_q['score'] < base_q['score'] - 1.0 or better_side_balance))
                        or better_four_zone
                    ):
                        loaded = flex_rows
                        loaded_ids = _loaded_block_unit_ids(loaded)
                        longitudinal_diag['Entscheidung'] = 'Flexible Verladung übernommen'
                        longitudinal_diag.setdefault('Flexible Verladung', {})['Gültige Variante gefunden'] = 1
                else:
                    longitudinal_diag.setdefault('Flexible Verladung', {})[flex_reason] = 1

        # Optionale Kurzteilbasis: zwei kurze Endelemente je Seite hintereinander
        # statt aufeinander. Keine Aenderung an der Standardverladung.
        if flexible_lane_compare and allow_stack and allow_beside and len(loaded) >= 6:
            from loading_longitudinal_pairs import build_paired_short_base

            paired_rows, paired_reason = build_paired_short_base(
                loaded, platform_row, gap_mm=gap_default
            )
            if not paired_rows.empty:
                paired_platform = pd.DataFrame([platform_row])
                paired_ok = (
                    sorted(_loaded_block_unit_ids(paired_rows)) == sorted(wanted_ids)
                    and find_geometry_conflicts(paired_rows, paired_platform).empty
                    and _pinned_manual_support_chain_issues(paired_rows, paired_platform).empty
                    and _pinned_manual_physical_conflicts(paired_rows).empty
                    and _pinned_manual_unloading_issues(paired_rows, loaded).empty
                )
                if paired_ok:
                    before = _loading_layout_quality(loaded, platform_row)
                    after = _loading_layout_quality(paired_rows, platform_row)
                    if (
                        after['sp_mm'] <= before['sp_mm'] + 1.0
                        and after['overhang_mm'] <= before['overhang_mm'] + 1.0
                        and after['height_mm'] < before['height_mm'] - 1.0
                    ):
                        loaded = paired_rows
                        loaded_ids = _loaded_block_unit_ids(loaded)
                        longitudinal_diag['Entscheidung'] = (
                            'Flexible Verladung übernommen (kurze Basis hintereinander)'
                        )
                        _longitudinal_diag_hit(
                            longitudinal_diag, 'Kurze Basis hintereinander', 'Gültige Variante gefunden'
                        )
                    else:
                        _longitudinal_diag_hit(
                            longitudinal_diag, 'Kurze Basis hintereinander', 'Keine Verbesserung bei SP, Überhang und Höhe'
                        )
                else:
                    _longitudinal_diag_hit(
                        longitudinal_diag, 'Kurze Basis hintereinander', 'Sicherheits- oder Entnahmereihenfolgeprüfung'
                    )
            else:
                _longitudinal_diag_hit(
                    longitudinal_diag, 'Kurze Basis hintereinander', paired_reason
                )

        ranked_block = block_units_top.copy()
        ranked_block['_terminal_rank'] = pd.to_numeric(
            ranked_block.get('Logische_Reihenfolge_im_Block'), errors='coerce'
        )
        ranked_block = ranked_block[ranked_block['_terminal_rank'].notna()].sort_values(
            '_terminal_rank', kind='stable'
        )
        terminal_six = ranked_block.tail(6)
        terminal_heights = pd.to_numeric(terminal_six.get('Höhe_mm'), errors='coerce')
        has_complete_terminal_six = (
            len(terminal_six) == 6
            and not terminal_heights.isna().any()
            and terminal_heights.max() - terminal_heights.min() <= 1.0
            and (
                'Profil' not in terminal_six.columns
                or terminal_six['Profil'].astype(str).nunique(dropna=False) == 1
            )
        )
        # The normal planner must remain exactly untouched unless the explicit
        # option is enabled.  With it enabled, a temporarily taller plan is
        # only a candidate: the complete bundle block is subsequently repacked
        # and validated against the original platform height.
        if (
            bool(enable_multilayer_compaction)
            and has_complete_terminal_six
            and set(wanted_ids) != set(loaded_ids)
        ):
            provisional_platform = platform_row.copy()
            original_max_height = safe_number(platform_row.get('Max_Höhe_mm'))
            provisional_platform['Max_Höhe_mm'] = max(
                original_max_height,
                original_max_height
                + float(pd.to_numeric(block_units_top['Höhe_mm'], errors='coerce').fillna(0).max())
                + layer_default,
            )
            provisional_df = pd.DataFrame([provisional_platform]).reset_index(drop=True)
            placements_try, _summary_try = create_loading_plan(
                physical_order, provisional_df, base_wood_height=base_default,
                layer_spacer_height=layer_default, gap_length=gap_default,
                allow_beside=allow_beside, allow_stack=allow_stack,
                allow_rotation=allow_rotation,
                bundle_order_flex_percent=bundle_order_flex_percent,
                prevent_wide_on_narrow=prevent_wide_on_narrow,
                min_support_width_ratio=compaction_planning_support_ratio,
                max_unsupported_length_mm=max_unsupported_length_mm,
                max_unsupported_side_mm=max_unsupported_side_mm,
                max_unsupported_length_percent=max_unsupported_length_percent,
                max_unsupported_side_percent=max_unsupported_side_percent,
                prefer_length_before_stack=prefer_length_before_stack,
                prefer_support_quality=prefer_support_quality,
            )
            loaded = placements_try[placements_try['Pritsche'] != 'NICHT VERLADEN'].copy()
            loaded_ids = _loaded_block_unit_ids(loaded)
            if set(wanted_ids) == set(loaded_ids):
                loaded, _summary_try = apply_main_loading_postprocess(
                    loaded, _summary_try, pd.DataFrame([platform_row]),
                    gap_mm=gap_default, center_geometric=True,
                    enable_multilayer_compaction=True,
                    bundles_only_compaction=bool(use_bundles),
                    avoid_unnecessary_overhang=avoid_unnecessary_overhang,
                )
                loaded_ids = _loaded_block_unit_ids(loaded)
                too_high = (
                    not loaded.empty
                    and (pd.to_numeric(loaded['Z_mm'], errors='coerce')
                         + pd.to_numeric(loaded['Höhe_mm'], errors='coerce')
                         > original_max_height + 0.1).any()
                )
                if too_high or not find_geometry_conflicts(
                    loaded, pd.DataFrame([platform_row])
                ).empty:
                    loaded_ids = []
        if wide_integrated_compare and use_bundles and set(wanted_ids) == set(loaded_ids):
            from loading_shelf_search import _respects_order
            physical_ranks = {str(u['Einheit_ID']): i for i, (_, u) in enumerate(physical_order.iterrows())}
            real_load = loaded.loc[loaded['Typ'].apply(_is_real_load_type_value)]
            if not _respects_order(real_load, physical_ranks):
                loaded_ids = []
        if set(wanted_ids) != set(loaded_ids) and not area_fallback.empty:
            return True, area_fallback, recompute_summary_from_placements(area_fallback, platform_df)
        if (set(wanted_ids) != set(loaded_ids) and wide_integrated_compare
                and use_bundles and allow_beside and allow_stack
                and block_units_top['Typ'].eq('Bund').any()):
            from loading_dynamic_bundle_spread import pack_spread_bundles
            spread, spread_summary = pack_spread_bundles(
                physical_order, platform_row,
                init_platform_state=init_platform_state,
                can_place_stable=can_place_stable, commit_place=commit_place,
                geometry=find_geometry_conflicts, support_chain=_pinned_manual_support_chain_issues,
                physical=_pinned_manual_physical_conflicts,
                recompute_summary=recompute_summary_from_placements,
                base_default=base_default, layer_default=layer_default, gap_default=gap_default,
                min_support_ratio=compaction_planning_support_ratio,
                max_unsupported_length_mm=max_unsupported_length_mm,
                max_unsupported_side_mm=max_unsupported_side_mm,
                max_unsupported_length_percent=max_unsupported_length_percent,
                max_unsupported_side_percent=max_unsupported_side_percent,
                beam_width=16,
                accept_candidate=lambda c: compute_loading_warnings(c, platform_df).empty and not resultant_issues(c, platform_row),
            )
            if not spread.empty:
                loaded, _summary_try = spread, spread_summary
                loaded_ids = _loaded_block_unit_ids(loaded)
                longitudinal_diag['Entscheidung'] = 'Bundflächen / Längsverladung übernommen'
        if set(wanted_ids) != set(loaded_ids):
            return False, pd.DataFrame(), pd.DataFrame()
        # Auch bei erfolgreicher Bauteilbelegung duerfen Unterbau und Ladung
        # nicht ineinander stehen. Diese Pruefung fehlte am Blockabschluss.
        if not _loading_platform_geometry_safe(loaded, platform_row) or (
                wide_integrated_compare and resultant_issues(loaded, platform_row)):
            if not area_fallback.empty:
                return True, area_fallback, recompute_summary_from_placements(area_fallback, platform_df)
            return False, pd.DataFrame(), pd.DataFrame()
        # Die vollständige Auflagergeometrie für Nachbearbeitung und
        # Sicherheitsprüfung erhalten; nur echte Ladungen wurden oben verglichen.
        if 'Ebene' in loaded.columns:
            loaded['Ebene'] = loaded['Ebene'].astype(str).apply(
                lambda v: v if 'V21 Pritschenblock' in v else f'{v} / V21 Pritschenblock'
            )
        summary = recompute_summary_from_placements(loaded, platform_df)
        if bool(prefer_length_before_stack or flexible_lane_compare or four_zone_compare or flexible_width_compare or prefer_side_balance):
            loaded.attrs['longitudinal_diagnostic'] = longitudinal_diag
        return True, loaded, summary

    def _find_max_part_block_for_platform(parts_df: pd.DataFrame, platform_row: pd.Series, unit_start: int, exact_count: bool = False) -> Dict[str, Any]:
        """Sucht den grössten gültigen, fortlaufenden Bauteilblock für genau diese Pritsche.

        V21/V22-Änderung:
        Ein früher Kandidat darf fehlschlagen, ohne dass die Suche sofort abbricht.
        Grund: Durch einen zusätzlichen Bauteil kann sich die Bundbildung ändern; dadurch kann
        ein grösserer Block wieder sauberer packbar sein als ein kleiner Zwischenkandidat.
        Abgebrochen wird nur, wenn das rohe Bauteilgewicht bereits über der zulässigen
        Pritschenlast liegt, weil mehr Bauteile dann sicher nicht helfen können.
        """
        best_n = 0
        best_units = pd.DataFrame()
        best_loaded = pd.DataFrame()
        best_summary = pd.DataFrame()
        max_n = len(parts_df)
        platform_label = str(platform_row.get('Pritsche', platform_row.get('Pritschenname', 'Pritsche')))
        max_weight = safe_number(platform_row.get('Max_Gewicht_kg'), 0.0)
        tare = safe_number(platform_row.get('Eigengewicht_Pritsche_kg'), 0.0)
        tests_done = 0
        failed_candidates = 0
        best_bundle_limit = float(max_bundle_weight)
        optimize_bundle_weight = bool((dynamic_length_compare or wide_integrated_compare) and use_bundles)
        trial_weights = [float(max_bundle_weight)]
        if optimize_bundle_weight:
            # The maximum is a ceiling. Test smaller contiguous bundles
            # independently of the optional unloading-order relaxation.
            trial_weights = list(dict.fromkeys(
                round(float(max_bundle_weight) * factor, 2)
                for factor in ((1., .85, .65, .5) if wide_integrated_compare
                               else (1., .9, .8, .72, .65, .6, .5))
                if float(max_bundle_weight) * factor > 0.
            ))

        def _test_part_count(n: int) -> bool:
            nonlocal best_n, best_units, best_loaded, best_summary
            nonlocal best_bundle_limit, tests_done, failed_candidates
            part_block = parts_df.iloc[:n].copy().reset_index(drop=True)
            best_quality = None
            seen = set()
            for trial_weight, match_dimensions in (
                [(w, False) for w in trial_weights] +
                ([(w, True) for w in dict.fromkeys(
                    trial_weights + [round(float(max_bundle_weight)*f,2) for f in (.95,.85)]
                )] if optimize_bundle_weight else [])
            ):
                block_units = _build_units_for_part_block(
                    part_block, unit_start, platform_label, trial_weight,
                    trial_match_dimensions=match_dimensions,
                )
                if block_units.empty:
                    failed_candidates += 1
                    continue
                # Equal partitions have identical geometry and ranks.
                signature = tuple(block_units['Bauteile_Liste'].astype(str))
                if signature in seen:
                    continue
                seen.add(signature)
                tests_done += 1
                ok, loaded, summary = _pack_block_units_on_platform(
                    block_units, platform_row, exact_count=exact_count
                )
                if not ok:
                    failed_candidates += 1
                    continue
                if optimize_bundle_weight:
                    quality = _loading_layout_quality(loaded, platform_row)
                    warnings = compute_loading_warnings(
                        loaded, pd.DataFrame([platform_row])
                    )
                    # Never trade away a warning-free plan for a lower
                    # tower. Prefer the lowest complete checked load.
                    if wide_integrated_compare:
                        bundled_members = int(block_units.loc[block_units['Typ'].eq('Bund'), 'Anzahl_Bauteile'].sum())
                        # The operator explicitly chose bundles for handling.
                        # Prefer actual warning-free bundled members, then the
                        # flattest of the compatible mass/weight partitions.
                        key = (len(warnings), -bundled_members, quality['height_mm'],
                               quality['score'], len(block_units))
                    else:
                        key = (len(warnings), quality['height_mm'],
                               quality['score'], len(block_units))
                else:
                    key = (0,)
                if best_quality is None or key < best_quality:
                    best_quality = key
                    best_n = n
                    best_units = block_units
                    best_loaded = loaded
                    best_summary = summary
                    best_bundle_limit = trial_weight
                if not optimize_bundle_weight:
                    break
            return best_quality is not None

        # Das Gewicht liefert unabhängig von der Geometrie eine harte Obergrenze.
        weight_limit_n = max_n
        if max_weight > 0 and 'Gewicht_kg' in parts_df.columns:
            cumulative_weight = pd.to_numeric(parts_df['Gewicht_kg'], errors='coerce').fillna(0.0).cumsum() + tare
            over_limit = cumulative_weight > max_weight + 0.001
            if bool(over_limit.any()):
                weight_limit_n = int(over_limit.to_numpy().argmax())

        # Gesucht ist ausschliesslich der grösste gültige Block. Deshalb wird
        # von der gewichtsbedingten Obergrenze abwärts geprüft und beim ersten
        # Treffer beendet. Das bleibt auch bei nicht-monotoner Bundbildung und
        # umgedrehter physischer Reihenfolge exakt, spart aber sämtliche Tests
        # für kleinere Blöcke nach dem bereits gefundenen Maximum.
        counts = ([max_n] if max_n <= weight_limit_n else []) if exact_count else range(weight_limit_n, 0, -1)
        for n in counts:
            if _test_part_count(n):
                break

        # Additional bounded search on the largest already accepted block.
        # It never sacrifices a part, Pritsche, or an existing good low plan.
        # Short elements can form separate mass-matched units, so the real
        # long surfaces are available for longitudinally spreading the bundles.
        if (best_n > 0 and optimize_bundle_weight and allow_beside and allow_stack
                and best_units['Typ'].astype(str).eq('Bund').any()
                and not yes_no_to_bool(platform_row.get('Runge_aktiv', False))):
            baseline_quality = _loading_layout_quality(best_loaded, platform_row)
            baseline_cog = _load_center_of_gravity_values_for_platform(best_loaded, platform_row)
            base_dx = abs(float(baseline_cog['Schwerpunkt_Abstand_X_mm']))
            base_dy = abs(float(baseline_cog['Schwerpunkt_Abstand_Y_mm']))
            deck_length = safe_number(platform_row.get('Länge_mm'))
            deck_width = safe_number(platform_row.get('Breite_mm'))
            if (baseline_quality['height_mm'] > max(2000., .75*safe_number(platform_row.get('Max_Höhe_mm')))
                    or base_dx > max(250., .10*deck_length)
                    or base_dy > max(100., .10*deck_width)):
                # On Streamlit a source update can precede a Python module
                # reload. Verify the actually imported search implementation.
                import importlib
                spread_module = importlib.import_module('loading_dynamic_bundle_spread')
                if getattr(spread_module, 'BUNDLE_SPREAD_REVISION', '') != BUNDLE_LAYOUT_REVISION:
                    spread_module = importlib.reload(spread_module)
                pack_spread_bundles = spread_module.pack_spread_bundles
                deck_frame = pd.DataFrame([platform_row])
                current_warnings = len(compute_loading_warnings(best_loaded, deck_frame))
                spread_key = (current_warnings, baseline_quality['height_mm'], base_dx, base_dy,
                              baseline_quality['overhang_mm'])
                block = parts_df.iloc[:best_n].copy().reset_index(drop=True)
                baseline_span = (float(best_loaded['X_mm'].min()),
                                 float((best_loaded['X_mm'] + best_loaded['Länge_mm']).max()))
                signatures = set()
                trace_event('Bundflächen: Zusatzsuche aktiv', pritsche=platform_label,
                            revision=BUNDLE_LAYOUT_REVISION, teile=best_n,
                            alte_hoehe=baseline_quality['height_mm'],
                            alter_x_abstand=base_dx, alter_y_abstand=base_dy)

                def _spread_evaluation(candidate):
                    q = _loading_layout_quality(candidate, platform_row)
                    cg = _load_center_of_gravity_values_for_platform(candidate, platform_row)
                    dx = abs(float(cg['Schwerpunkt_Abstand_X_mm']))
                    dy = abs(float(cg['Schwerpunkt_Abstand_Y_mm']))
                    warnings = len(compute_loading_warnings(candidate, deck_frame))
                    key = (warnings, q['height_mm'], dx, dy, q['overhang_mm'])
                    return key

                def _spread_acceptable(candidate):
                    if wide_integrated_compare and resultant_issues(candidate, platform_row):
                        return False
                    key = _spread_evaluation(candidate)
                    return (key[0] <= current_warnings and key[2] <= base_dx+1.
                            and key[3] <= base_dy+10. and key < spread_key)

                # First use the same groups of atomic load units as the
                # single-part geometry solver; also compare mass-matched
                # bundles. All partitions remain contiguous and are packed
                # from real deck and top faces, not from nominal towers.
                partitions = [(best_bundle_limit, best_units.copy())]
                partitions.extend((trial_weight, _build_units_for_part_block(
                    block, unit_start, platform_label, trial_weight,
                    trial_match_dimensions=True,
                )) for trial_weight in dict.fromkeys(round(float(max_bundle_weight)*f,2)
                                                      for f in (1., .9, .85, .8, .6)))
                for trial_weight, units_trial in partitions:
                    if units_trial.empty or len(units_trial)>26:
                        continue
                    signature = tuple(units_trial['Bauteile_Liste'].astype(str))
                    if signature in signatures:
                        continue
                    signatures.add(signature)
                    if not units_trial['Typ'].eq('Bund').any():
                        continue
                    if wide_integrated_compare:
                        old_members = best_units.loc[best_units['Typ'].eq('Bund'), 'Anzahl_Bauteile'].sum()
                        new_members = units_trial.loc[units_trial['Typ'].eq('Bund'), 'Anzahl_Bauteile'].sum()
                        if new_members < old_members:
                            continue
                    candidate, candidate_summary = pack_spread_bundles(
                        units_trial.iloc[::-1].reset_index(drop=True), platform_row,
                        init_platform_state=init_platform_state,
                        can_place_stable=can_place_stable, commit_place=commit_place,
                        geometry=find_geometry_conflicts,
                        support_chain=_pinned_manual_support_chain_issues,
                        physical=_pinned_manual_physical_conflicts,
                        recompute_summary=recompute_summary_from_placements,
                        base_default=base_default, layer_default=layer_default, gap_default=gap_default,
                        min_support_ratio=compaction_planning_support_ratio,
                        max_unsupported_length_mm=max_unsupported_length_mm,
                        max_unsupported_side_mm=max_unsupported_side_mm,
                        max_unsupported_length_percent=max_unsupported_length_percent,
                        max_unsupported_side_percent=max_unsupported_side_percent,
                        height_limit=spread_key[1],
                        span_limit=baseline_span if avoid_unnecessary_overhang else None,
                        accept_candidate=_spread_acceptable,
                        cog_limits=(base_dx+1., base_dy+10.),
                    )
                    if candidate.empty:
                        trace_event('Bundflächen: Variante behält Altplan', pritsche=platform_label,
                                    bundlimit=trial_weight, einheiten=len(units_trial))
                        continue
                    key = _spread_evaluation(candidate)
                    if _spread_acceptable(candidate):
                        best_units=units_trial.copy()
                        best_units['Bundbildung'] += ' / Bundflächen längs verteilt'
                        best_loaded=candidate
                        best_summary=candidate_summary
                        best_bundle_limit=trial_weight
                        spread_key=key
                        trace_event('Bundflächen: sicherere Anordnung übernommen',
                                    pritsche=platform_label, bundlimit=trial_weight,
                                    einheiten=len(best_units), hoehe=key[1],
                                    x_abstand=key[2], y_abstand=key[3], warnungen=key[0])

        if best_n > 0:
            if 'Bundbildung' in best_units.columns:
                best_units['Bundbildung'] = best_units['Bundbildung'].astype(str) + f' / Kandidaten geprüft: {tests_done}, verworfen: {failed_candidates}'
                if best_bundle_limit < float(max_bundle_weight)-.01:
                    best_units['Bundbildung'] = (
                        best_units['Bundbildung'].astype(str)
                        + f' / Bundlimit optimiert: {best_bundle_limit:.0f} kg'
                        + f' (Max. {float(max_bundle_weight):.0f} kg)'
                    )
            if 'Ebene' in best_loaded.columns:
                best_loaded['Ebene'] = best_loaded['Ebene'].astype(str) + f' / Blocktest {tests_done}'

        return {
            'parts_count': best_n,
            'units': best_units,
            'loaded': best_loaded,
            'summary': best_summary,
            'tests_done': tests_done,
            'failed_candidates': failed_candidates,
        }

    def _simulate_option_by_parts(option_row: pd.Series, remaining_df: pd.DataFrame, fuhre_nr: int, unit_start: int) -> Optional[Dict[str, Any]]:
        option_name = str(option_row['Fuhrenoption'])
        trip_platforms = _prepare_trip_platforms(option_name, fuhre_nr)
        if trip_platforms.empty:
            return None

        cursor = 0
        unit_counter = unit_start
        placement_frames: List[pd.DataFrame] = []
        summary_frames: List[pd.DataFrame] = []
        used_platform_frames: List[pd.DataFrame] = []
        unit_frames: List[pd.DataFrame] = []
        diagnostic_rows: List[Dict[str, str]] = []
        loaded_part_count = 0
        first_label = ''
        last_label = ''

        for _, platform_row in trip_platforms.sort_values('Pritschen_Reihenfolge', kind='stable').iterrows():
            if cursor >= len(remaining_df):
                break
            candidate = _find_max_part_block_for_platform(remaining_df.iloc[cursor:].reset_index(drop=True), platform_row, unit_counter)
            if int(candidate.get('parts_count', 0)) <= 0:
                continue
            n = int(candidate['parts_count'])
            block_parts = remaining_df.iloc[cursor:cursor + n].copy().reset_index(drop=True)
            if not first_label and not block_parts.empty:
                first_label = _make_part_label(block_parts.iloc[0])
            if not block_parts.empty:
                last_label = _make_part_label(block_parts.iloc[-1])

            units_for_platform = candidate['units'].copy()
            unit_counter += len(units_for_platform)
            if bool(prefer_length_before_stack or flexible_lane_compare or four_zone_compare or flexible_width_compare or prefer_side_balance):
                details = candidate['loaded'].attrs.get('longitudinal_diagnostic', {})
                if details:
                    parts = []
                    for variant in ('Zwei Längsstapel', 'Lange Brückenlagen', 'Flexible Verladung'):
                        counts = details.get(variant, {})
                        if counts:
                            # Die zaehlbaren Ablehnungen stehen vor dem
                            # allgemeinen Status. Bis zu drei Hauptursachen.
                            reasons = sorted(
                                ((key, value) for key, value in counts.items()
                                 if key != 'Gültige Variante gefunden'),
                                key=lambda pair: (-pair[1], pair[0]),
                            )
                            if 'Gültige Variante gefunden' in counts:
                                parts.append(f"{variant}: gültig")
                            elif reasons:
                                parts.append(
                                    f"{variant}: " +
                                    "; ".join(f"{name} ({n})" for name, n in reasons[:3])
                                )
                    diagnostic_rows.append({
                        'Pritsche': str(platform_row.get('Pritschenname', platform_row.get('Pritsche', ''))),
                        'Ergebnis': str(details.get('Entscheidung', '')),
                        'Prüfungen': ' | '.join(parts) or 'Keine Auswertung vorhanden',
                    })
            placement_frames.append(candidate['loaded'])
            summary_frames.append(candidate['summary'])
            used_platform_frames.append(pd.DataFrame([platform_row]))
            unit_frames.append(units_for_platform)
            cursor += n
            loaded_part_count += n

        if loaded_part_count <= 0:
            return None

        loaded_try = pd.concat(placement_frames, ignore_index=True) if placement_frames else pd.DataFrame()
        summary_try = pd.concat(summary_frames, ignore_index=True) if summary_frames else pd.DataFrame()
        platforms_used = pd.concat(used_platform_frames, ignore_index=True) if used_platform_frames else pd.DataFrame()
        units_used = pd.concat(unit_frames, ignore_index=True) if unit_frames else pd.DataFrame()
        loaded_weight = float(loaded_try['Gewicht_kg'].sum()) if not loaded_try.empty else 0.0
        used_platforms = int(loaded_try['Pritsche'].nunique()) if not loaded_try.empty else 0
        priority = safe_number(option_row.get('Priorität'), 999)
        # Priorität: möglichst viele fortlaufende Bauteile, dann Gewicht, dann weniger Pritschen.
        score = (loaded_part_count * 1000000.0) + loaded_weight - (used_platforms * 100.0) - (priority * 10.0)
        return {
            'score': score,
            'option_name': option_name,
            'trip_platforms': platforms_used,
            'summary_try': summary_try,
            'loaded_try': loaded_try,
            'units_used': units_used,
            'parts_loaded_count': loaded_part_count,
            'loaded_weight': loaded_weight,
            'first_label': first_label,
            'last_label': last_label,
            'next_unit_counter': unit_counter,
            'longitudinal_diagnostic_rows': diagnostic_rows,
        }

    if enabled_options.empty:
        not_loaded, units_left = _make_not_loaded_rows_from_parts(remaining_parts, 'keine Fuhrenoption freigegeben', 1)
        return not_loaded, pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), units_left

    def _current_split_block(parts_df: pd.DataFrame) -> Tuple[pd.DataFrame, str]:
        """Liefert den aktuell freigegebenen Bauteilblock für eine Fuhre.

        Wenn Restplatz nicht mit der nächsten Gruppe aufgefüllt werden soll,
        wird nur die erste Attributgruppe freigegeben. Sonst bleibt die
        vollständige Restliste gültig.
        """
        if (
            not split_attr_clean
            or bool(fill_remainder_next_group)
            or parts_df.empty
            or '_Fuhren_Trennung_Key' not in parts_df.columns
        ):
            return parts_df, ''
        first_key = _format_label_value(parts_df.iloc[0].get('_Fuhren_Trennung_Key'))
        block_len = 0
        for _, r in parts_df.iterrows():
            if _format_label_value(r.get('_Fuhren_Trennung_Key')) != first_key:
                break
            block_len += 1
        if block_len <= 0:
            return parts_df.iloc[:0].copy(), first_key
        return parts_df.iloc[:block_len].copy().reset_index(drop=True), first_key

    fuhre_nr = 1
    unit_counter_global = 1
    last_option_name = ''
    while not remaining_parts.empty and fuhre_nr <= max_fuhren:
        allowed_parts_for_fuhre, active_split_group = _current_split_block(remaining_parts)
        if allowed_parts_for_fuhre.empty:
            break

        best_try = None
        attempts: List[Dict[str, Any]] = []
        for _, option_row in enabled_options.iterrows():
            attempt = _simulate_option_by_parts(option_row, allowed_parts_for_fuhre, fuhre_nr, unit_counter_global)
            if attempt is None:
                continue
            attempts.append(attempt)
            if dynamic_length_compare and use_bundles:
                def _dynamic_trip_key(result):
                    real = result['loaded_try']
                    real = real[real['Typ'].apply(_is_real_load_type_value)]
                    warnings = compute_loading_warnings(
                        result['loaded_try'], result['trip_platforms']
                    )
                    return (-int(result['parts_loaded_count']),
                            len(result['trip_platforms']), len(warnings),
                            float((real['Z_mm'] + real['Höhe_mm']).max()),
                            -float(result['score']))
                if best_try is None or _dynamic_trip_key(attempt) < _dynamic_trip_key(best_try):
                    best_try = attempt
            elif best_try is None or attempt['score'] > best_try['score']:
                best_try = attempt

        if wide_integrated_compare and attempts:
            # The 70% stable-vehicle rule may otherwise pick TWO decks even
            # though a released single deck carries the entire same PB block.
            # Compare the actual complete layouts, not raw priority or tower seeds.
            maximum = max(int(a['parts_loaded_count']) for a in attempts)
            complete = [a for a in attempts if int(a['parts_loaded_count']) == maximum]
            minimum_decks = min(len(a['trip_platforms']) for a in complete)
            contenders = []
            for candidate in sorted(complete, key=lambda a: len(a['trip_platforms'])):
                deck_count = len(candidate['trip_platforms'])
                if deck_count > minimum_decks and any(a['wide_quality'][0] == 0 for a in contenders):
                    break
                if center_geometric:
                    proposed, proposed_summary = apply_main_loading_postprocess(
                        candidate['loaded_try'], candidate['summary_try'], candidate['trip_platforms'],
                        gap_mm=gap_default, center_geometric=True,
                        enable_multilayer_compaction=enable_multilayer_compaction,
                        bundles_only_compaction=bool(use_bundles),
                        avoid_unnecessary_overhang=avoid_unnecessary_overhang,
                        enable_area_search=bool(allow_beside),
                        area_allow_stack=allow_stack, area_prefer_support_quality=prefer_support_quality,
                        wide_integrated_compare=True)
                    # A postprocess may translate a deck but never add warnings,
                    # lose units, or invert overlapping unloading ranks.
                    original = candidate['loaded_try']
                    decks = candidate['trip_platforms']
                    from loading_shelf_search import _respects_order
                    order_ok = True
                    for _, deck in decks.iterrows():
                        old_rows = original.loc[original.Pritsche.eq(deck.Pritsche)
                                                & original['Typ'].apply(_is_real_load_type_value)]
                        new_rows = proposed.loc[proposed.Pritsche.eq(deck.Pritsche)
                                                & proposed['Typ'].apply(_is_real_load_type_value)]
                        ids = old_rows.sort_values('Logische_Reihenfolge_im_Block', ascending=False).Einheit_ID
                        if (sorted(ids.astype(str)) != sorted(new_rows.Einheit_ID.astype(str))
                                or not _respects_order(new_rows, {str(uid): i for i, uid in enumerate(ids)})):
                            order_ok = False
                            break
                    if (order_ok and all(not resultant_issues(proposed.loc[proposed.Pritsche.eq(deck.Pritsche)], deck)
                                         for _, deck in decks.iterrows())
                            and len(compute_loading_warnings(proposed, decks))
                            <= len(compute_loading_warnings(original, decks))):
                        candidate['loaded_try'], candidate['summary_try'] = proposed, proposed_summary
                real = candidate['loaded_try']
                real = real.loc[real['Typ'].apply(_is_real_load_type_value)]
                warnings = compute_loading_warnings(candidate['loaded_try'], candidate['trip_platforms'])
                from loading_area_search import _metrics
                qualities = [_metrics(real.loc[real.Pritsche.eq(deck.Pritsche)], deck)
                             for _, deck in candidate['trip_platforms'].iterrows()]
                bundled_members = int(real.loc[real.Typ.eq('Bund'), 'Anzahl_Bauteile'].sum())
                candidate['wide_quality'] = (
                    len(warnings), deck_count, -bundled_members if use_bundles else 0, max(q['height'] for q in qualities),
                    sum(q['z'] for q in qualities), sum(q['x']+q['y'] for q in qualities),
                    -float(candidate['score']))
                trace_event('Breite_Fuhrenvergleich', Fuhre=fuhre_nr,
                            Option=candidate['option_name'], Bauteile=maximum,
                            Pritschen=deck_count, Qualität=candidate['wide_quality'])
                contenders.append(candidate)
            best_try = min(contenders, key=lambda a: a['wide_quality'])
            chosen_decks = len(best_try['trip_platforms'])
            trace_event('Breite_Fuhrenwahl', Fuhre=fuhre_nr, Option=best_try['option_name'],
                        Bauteile=maximum, Pritschen=chosen_decks)
            previous_diagnostics = best_try['longitudinal_diagnostic_rows']
            best_try['longitudinal_diagnostic_rows'] = [
                {'Pritsche': str(deck.Pritschenname),
                 'Ergebnis': f"Gewählte Fuhrenoption: {best_try['option_name']}; {maximum} Bauteile auf {chosen_decks} Pritsche(n)",
                 'Prüfungen': 'Endplan: ' + ', '.join(dict.fromkeys(
                     best_try['loaded_try'].loc[
                         best_try['loaded_try'].Pritsche.eq(deck.Pritsche), 'Ebene'
                     ].astype(str).tolist()))}
                for _, deck in best_try['trip_platforms'].iterrows()] + [
                    dict(d, Ergebnis='Zwischenprüfung: ' + d['Ergebnis']) for d in previous_diagnostics]
        if bool(prefer_stable_option) and last_option_name and attempts and not wide_integrated_compare:
            stable_attempts = [a for a in attempts if str(a.get('option_name', '')) == last_option_name]
            if stable_attempts:
                stable_try = max(stable_attempts, key=lambda a: a.get('parts_loaded_count', 0))
                best_parts = max(int(a.get('parts_loaded_count', 0)) for a in attempts)
                stable_parts = int(stable_try.get('parts_loaded_count', 0))
                # Ein Wechsel lohnt sich erst, wenn die bisherige Kombination
                # deutlich schlechter ausnutzt. Kleine Differenzen rechtfertigen
                # keine zusätzliche Pritschenart und kein unruhiges Fuhrenbild.
                if stable_parts > 0 and stable_parts >= max(1, int(best_parts * 0.70)):
                    best_try = stable_try

        if best_try is None or int(best_try.get('parts_loaded_count', 0)) <= 0:
            break

        all_placements.append(best_try['loaded_try'])
        all_summary.append(best_try['summary_try'])
        all_platforms.append(best_try['trip_platforms'])
        all_units.append(best_try['units_used'])
        unit_counter_global = int(best_try.get('next_unit_counter', unit_counter_global + len(best_try['units_used'])))
        last_option_name = str(best_try.get('option_name', '') or '')

        fuhren_log.append({
            'Fuhre_Nr': fuhre_nr,
            'Fuhrenoption': best_try['option_name'],
            'Bauteile': int(best_try['parts_loaded_count']),
            'Verladeeinheiten': int(len(best_try['units_used'])) if best_try['units_used'] is not None else 0,
            'Gewicht_kg': round(float(best_try['loaded_weight']), 2),
            'Pritschen': ', '.join(best_try['trip_platforms']['Pritschenname'].astype(str).tolist()) if not best_try['trip_platforms'].empty else '',
            'Reihenfolge': 'V21 Blockprüfung: Kandidaten testen -> gültigen Max-Block fixieren -> Bund -> unten packen',
            'Erste_Bauteilnummer': best_try.get('first_label', ''),
            'Letzte_Bauteilnummer': best_try.get('last_label', ''),
            'Pritschen_Trennattribut': split_attr_clean,
            'Pritschen_Trenngruppe': active_split_group,
            'Restplatz_mit_naechster_Gruppe_auffuellen': bool(fill_remainder_next_group),
            'Diagnose_Längsstapel': ' / '.join(
                f"{d['Pritsche']}: {d['Ergebnis']} | {d['Prüfungen']}"
                for d in best_try.get('longitudinal_diagnostic_rows', [])
            ) if bool(wide_integrated_compare or prefer_length_before_stack or flexible_lane_compare or four_zone_compare or flexible_width_compare or prefer_side_balance) else '',
        })

        remaining_parts = remaining_parts.iloc[int(best_try['parts_loaded_count']):].copy().reset_index(drop=True)
        fuhre_nr += 1

    if not remaining_parts.empty:
        not_loaded, units_left = _make_not_loaded_rows_from_parts(
            remaining_parts,
            'passt in keine freigegebene Fuhrenoption mit V21 geprüfter Blocklogik',
            unit_counter_global,
        )
        if not not_loaded.empty:
            all_placements.append(not_loaded)
        if not units_left.empty:
            all_units.append(units_left)

    placements_df = pd.concat(all_placements, ignore_index=True) if all_placements else pd.DataFrame()
    summary_df = pd.concat(all_summary, ignore_index=True) if all_summary else pd.DataFrame()
    platforms_used_df = pd.concat(all_platforms, ignore_index=True) if all_platforms else pd.DataFrame()
    plan_units_df = pd.concat(all_units, ignore_index=True) if all_units else pd.DataFrame()

    # Once the deck count is known, try a balanced contiguous reallocation.
    # Only unrestricted wide mode; explicit PB boundaries and vehicle choice
    # are never changed. Rebuild units so bundles never cross the new cut.
    if (wide_integrated_compare and not split_attr_clean and remaining_parts.empty
            and len(platforms_used_df) > 1 and not placements_df.empty):
        from loading_weight_balance import balanced_counts, imbalance
        source_parts = sorted_parts.reset_index(drop=True)
        real = placements_df.loc[placements_df['Typ'].apply(_is_real_load_type_value)]
        deck_rows = [deck for _, deck in platforms_used_df.iterrows()]
        old_counts = [int(real.loc[real.Pritsche.eq(deck.Pritsche), 'Anzahl_Bauteile'].sum())
                      for deck in deck_rows]
        capacities = [safe_number(deck.get('Max_Gewicht_kg')) -
                      safe_number(deck.get('Eigengewicht_Pritsche_kg')) for deck in deck_rows]
        weights = pd.to_numeric(source_parts['Gewicht_kg'], errors='coerce').fillna(0.).tolist()
        old_max_height = max(float((real.Z_mm+real.Höhe_mm).max()), 0.)
        old_warnings = len(compute_loading_warnings(placements_df, platforms_used_df))
        old_bundled = int(real.loc[real.Typ.eq('Bund'), 'Anzahl_Bauteile'].sum())
        old_weights = [float(real.loc[real.Pritsche.eq(deck.Pritsche), 'Gewicht_kg'].sum())
                       for deck in deck_rows]
        if sum(old_counts) == len(source_parts) and min(old_counts) > 0 and min(capacities) > 0:
            chosen_balance = None
            chosen_score = None
            for counts in balanced_counts(weights, capacities, old_counts):
                rebuilt, new_units = [], []
                cursor, unit_start = 0, 1
                for n, deck in zip(counts, deck_rows):
                    block = source_parts.iloc[cursor:cursor+n].reset_index(drop=True)
                    trial = _find_max_part_block_for_platform(block, deck, unit_start, exact_count=True)
                    if trial['parts_count'] != n:
                        break
                    candidate = trial['loaded']
                    if resultant_issues(candidate, deck):
                        break
                    rebuilt.append(candidate)
                    new_units.append(trial['units'])
                    cursor += n
                    unit_start += len(trial['units'])
                if cursor != len(source_parts):
                    trace_event('Pritschen_Ausgleich_Kandidat', Bauteile=list(counts),
                                übernommen=False, Grund='Block nicht vollständig geprüft')
                    continue
                proposed = pd.concat(rebuilt, ignore_index=True)
                units_proposed = pd.concat(new_units, ignore_index=True)
                proposed_real = proposed.loc[proposed['Typ'].apply(_is_real_load_type_value)]
                new_weights = [float(proposed_real.loc[proposed_real.Pritsche.eq(deck.Pritsche), 'Gewicht_kg'].sum())
                               for deck in deck_rows]
                heights = [float((group.Z_mm+group.Höhe_mm).max())
                           for deck in deck_rows
                           for group in [proposed_real.loc[proposed_real.Pritsche.eq(deck.Pritsche)]]]
                new_warnings = len(compute_loading_warnings(proposed, platforms_used_df))
                new_bundled = int(proposed_real.loc[proposed_real.Typ.eq('Bund'), 'Anzahl_Bauteile'].sum())
                new_imbalance = imbalance(new_weights, capacities)
                valid = (
                    int(proposed_real.Anzahl_Bauteile.sum()) == len(source_parts)
                    and not proposed_real.Einheit_ID.duplicated().any()
                    and max(heights) <= old_max_height+.1
                    and new_warnings <= old_warnings
                    and new_bundled >= old_bundled
                    and new_imbalance < imbalance(old_weights, capacities)-.01
                )
                trace_event('Pritschen_Ausgleich_Kandidat', Bauteile=list(counts),
                            Höhen_mm=heights, Gewicht_kg=new_weights,
                            Warnungen=new_warnings, gültig=valid)
                if not valid:
                    continue
                # Do not accept the first centred but tall candidate. Keep
                # the lowest complete checked load within the weight balance
                # band; preserve the old bundle-specific selection.
                score = (new_warnings, new_imbalance > .10, max(heights),
                         sum(heights), new_imbalance)
                if chosen_score is None or score < chosen_score:
                    chosen_score = score
                    chosen_balance = (counts, proposed, units_proposed, proposed_real, new_weights)
                if use_bundles or (new_imbalance <= .03 and max(heights) <= .80*old_max_height):
                    break
            if chosen_balance is not None:
                counts, proposed, units_proposed, proposed_real, new_weights = chosen_balance
                placements_df, plan_units_df = proposed, units_proposed
                summary_df = recompute_summary_from_placements(proposed, platforms_used_df)
                cursor = 0
                for row in fuhren_log:
                    trip = [i for i, deck in enumerate(deck_rows) if int(deck.Fuhre_Nr) == int(row['Fuhre_Nr'])]
                    n = sum(counts[i] for i in trip)
                    trip_rows = proposed_real.loc[proposed_real.Fuhre_Nr.eq(row['Fuhre_Nr'])]
                    row.update(Bauteile=n, Verladeeinheiten=len(trip_rows),
                               Gewicht_kg=round(float(trip_rows.Gewicht_kg.sum()), 2),
                               Erste_Bauteilnummer=_make_part_label(source_parts.iloc[cursor]),
                               Letzte_Bauteilnummer=_make_part_label(source_parts.iloc[cursor+n-1]),
                               Reihenfolge='Gewichtsverteilung: fortlaufende, geprüfte Pritschenblöcke',
                               Diagnose_Längsstapel='Pritschen ausgeglichen: ' + ' / '.join(
                                   f'{deck_rows[i].Pritsche}: {counts[i]} Teile, {new_weights[i]:.0f} kg' for i in trip))
                    cursor += n
                trace_event('Pritschen_Gewichtsverteilung', vorher=old_counts, nachher=list(counts),
                            Gewicht_vorher=old_weights, Gewicht_nachher=new_weights)

    # Wide bundle mode: distribute stacked upper short members only after
    # the final deck assignment and weight balancing have been established.
    # Whole load-bearing bundles, other foundations and the original montage
    # sequence stay unchanged. This is not a modified bundle representation:
    # released short members are real individual loading/unloading units.
    if (wide_integrated_compare and use_bundles and allow_stack and allow_beside
            and not split_attr_clean and remaining_parts.empty
            and not placements_df.empty and not platforms_used_df.empty
            and not plan_units_df.empty):
        from loading_wide_short_bundles import spread_short_bundle_tops
        from loading_area_search import _metrics as short_bundle_metrics

        def _short_bundle_build(parts, bundle):
            return build_loading_units(
                parts, max_bundle_weight=max_bundle_weight, use_bundles=bundle,
                bundle_spacer_height=bundle_spacer_height,
                general_spacer_height=general_spacer_height,
                same_height=same_height, same_width=same_width, same_quality=same_quality,
                same_profile=same_profile, label_attr=label_attr, same_attrs=same_attrs)

        def _short_bundle_state(deck, rows):
            state = init_platform_state(deck, base_default, layer_default, gap_default)
            state.update(placements=rows.to_dict('records'),
                         total_weight=float(rows.Gewicht_kg.sum()),
                         prevent_wide_on_narrow=prevent_wide_on_narrow,
                         min_support_width_ratio=compaction_planning_support_ratio,
                         max_unsupported_length_mm=max_unsupported_length_mm,
                         max_unsupported_side_mm=max_unsupported_side_mm,
                         max_unsupported_length_percent=max_unsupported_length_percent,
                         max_unsupported_side_percent=max_unsupported_side_percent,
                         prefer_support_quality=prefer_support_quality)
            return state

        def _short_bundle_validate(candidate, original, deck):
            frame = pd.DataFrame([deck])
            old_labels = sorted(part for val in original.Bauteile_Liste for part in str(val).split('|'))
            new_labels = sorted(part for val in candidate.Bauteile_Liste for part in str(val).split('|'))
            return (old_labels == new_labels and not candidate.Einheit_ID.duplicated().any()
                    and int(candidate.Anzahl_Bauteile.sum()) == int(original.Anzahl_Bauteile.sum())
                    and abs(float(candidate.Gewicht_kg.sum())-float(original.Gewicht_kg.sum())) <= .05
                    and find_geometry_conflicts(candidate, frame).empty
                    and _pinned_manual_support_chain_issues(candidate, frame).empty
                    and _pinned_manual_physical_conflicts(candidate).empty
                    and not resultant_issues(candidate, deck)
                    and len(compute_loading_warnings(candidate, frame)) <= len(compute_loading_warnings(original, frame)))

        new_load, new_units, short_report = spread_short_bundle_tops(
            placements_df, plan_units_df, platforms_used_df, sorted_parts.reset_index(drop=True),
            build_units=_short_bundle_build, make_state=_short_bundle_state,
            can_place=can_place_stable, commit=commit_place,
            validate=_short_bundle_validate, metrics=short_bundle_metrics)
        if short_report:
            placements_df, plan_units_df = new_load, new_units
            summary_df = recompute_summary_from_placements(placements_df, platforms_used_df)
            for row in fuhren_log:
                trip_decks = platforms_used_df.loc[platforms_used_df.Fuhre_Nr.eq(row['Fuhre_Nr']), 'Pritsche']
                improvements = [r for r in short_report if r['Pritsche'] in trip_decks.tolist()]
                if improvements:
                    trip_units = plan_units_df.loc[plan_units_df.Pritschenblock.isin(trip_decks)]
                    row['Verladeeinheiten'] = len(trip_units)
                    row['Gewicht_kg'] = round(float(placements_df.loc[
                        placements_df.Pritsche.isin(trip_decks), 'Gewicht_kg'].sum()), 2)
                    row['Diagnose_Längsstapel'] = str(row.get('Diagnose_Längsstapel', '')) + ' | ' + ' / '.join(
                        f"{r['Pritsche']}: {r['Kurzteile']} kurze Bundeinzelteile auf {r['Kurzteil_Lagen']} Lagen verteilt"
                        for r in improvements)

    # Dynamische Längsverladung: nach der vollständigen Fuhren-/Blockplanung
    # die kurzen oberen Elemente über gemessene freie Auflageflächen verteilen.
    # Einmalig pro gültigem Gesamtergebnis; keine teure Wiederholung in
    # der maximalen Blocksuche. Die langen Elemente und Grundlagen bleiben fest.
    dynamic_layered_report = []
    if (dynamic_length_compare and not placements_df.empty
            and not platforms_used_df.empty and not plan_units_df.empty):
        from loading_dynamic_upper import distribute_short_parts_on_lower_surfaces
        compacted, compact_summary, dynamic_layered_report = (
            distribute_short_parts_on_lower_surfaces(
                placements_df, platforms_used_df, plan_units_df,
                geometry=find_geometry_conflicts,
                support_chain=_pinned_manual_support_chain_issues,
                physical=_pinned_manual_physical_conflicts,
                recompute_summary=recompute_summary_from_placements,
                min_support_ratio=max(.65, float(min_support_width_ratio)),
                extra_area_search=bool(enable_area_search and allow_beside),
            )
        )
        if dynamic_layered_report:
            placements_df, summary_df = compacted, compact_summary
    if dynamic_length_compare:
        placements_df.attrs['dynamic_layered_report'] = dynamic_layered_report

    if center_geometric and not (four_zone_compare or dynamic_length_compare or wide_integrated_compare) and not placements_df.empty and not platforms_used_df.empty:
        # V124: Hauptverladung nutzt die gemeinsame Nachlogik. Dieselbe Funktion
        # wird auch für „Welche Fuhre / Pritsche neu rechnen?“ verwendet.
        placements_df, summary_df = apply_main_loading_postprocess(
            placements_df, summary_df, platforms_used_df, gap_mm=gap_default, center_geometric=True,
            enable_multilayer_compaction=enable_multilayer_compaction,
            bundles_only_compaction=bool(use_bundles),
            avoid_unnecessary_overhang=avoid_unnecessary_overhang,
            enable_area_search=bool(enable_area_search and allow_beside),
            area_allow_stack=allow_stack,
            area_prefer_support_quality=prefer_support_quality,
            wide_integrated_compare=wide_integrated_compare,
        )

    if dynamic_length_compare:
        placements_df.attrs['dynamic_rejections'] = dynamic_rejections
    fuhren_log_df = pd.DataFrame(fuhren_log)
    return placements_df, summary_df, platforms_used_df, fuhren_log_df, plan_units_df

def create_loading_excel(
    parts_df: pd.DataFrame,
    units_df: pd.DataFrame,
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    options_df: Optional[pd.DataFrame] = None,
    fuhren_log_df: Optional[pd.DataFrame] = None,
    warnings_df: Optional[pd.DataFrame] = None,
    bsd_header_df: Optional[pd.DataFrame] = None,
    bsd_matrix_df: Optional[pd.DataFrame] = None,
    project_meta: Optional[Dict[str, Any]] = None,
    logo_bytes: Optional[bytes] = None,
    bundle_overview_only: bool = False,
) -> bytes:
    """Erstellt die Excel-Begleitdatei.

    Enthalten sind die kleinen optischen BSD-/Pritschenzettel je Pritsche
    sowie die gewünschten Zusatzregister: Bauteile, Fuhrenoptionen,
    Ladeplan_BSD_Kopf und Projektkopf.
    """
    project_meta = project_meta or {}
    # V104: Excel/BSD und PDF sprechen dieselbe Sprache:
    # vorne = Fahrtrichtung/Zugfahrzeug, links/rechts = Blick von hinten nach vorne.
    front_at_x_max = True
    left_at_y_max = True
    bundle_overview_only = bool(bundle_overview_only) or _project_meta_bool(project_meta, 'Bundnummern_nur_in_Verladung', False)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        # Gewünschte Zusatzregister für Kontrolle / Weiterverarbeitung.
        wrote_any_sheet = False
        if parts_df is not None and not parts_df.empty:
            parts_df.to_excel(writer, sheet_name='Bauteile', index=False)
            wrote_any_sheet = True
        if options_df is not None and not options_df.empty:
            options_df.to_excel(writer, sheet_name='Fuhrenoptionen', index=False)
            wrote_any_sheet = True
        if bsd_header_df is not None and not bsd_header_df.empty:
            bsd_header_df.to_excel(writer, sheet_name='Ladeplan_BSD_Kopf', index=False)
            wrote_any_sheet = True
        if project_meta:
            pd.DataFrame([{'Feld': k, 'Wert': v} for k, v in project_meta.items()]).to_excel(writer, sheet_name='Projektkopf', index=False)
            wrote_any_sheet = True
        if not wrote_any_sheet:
            pd.DataFrame([{'Hinweis': 'Keine belegte Pritsche / kein Ladeplan erzeugt.'}]).to_excel(writer, sheet_name='Hinweis', index=False)

        # Optische Ladeplan-BSD-Blätter erzeugen.
        try:
            from openpyxl.styles import Font, PatternFill, Border, Side, Alignment
            from openpyxl.utils import get_column_letter
        except Exception:
            # Falls openpyxl lokal nicht verfügbar ist, bleibt zumindest das Hinweisblatt erhalten.
            return output.getvalue()

        wb = writer.book

        def sheet_safe_name(value: str) -> str:
            cleaned = re.sub(r'[\\/*?:\[\]]', '_', str(value or 'Pritsche')).strip()
            cleaned = cleaned.replace(' ', '_')
            return cleaned[:31] or 'Pritsche'

        def unique_sheet_name(base: str) -> str:
            base = sheet_safe_name(base)
            if base not in wb.sheetnames:
                return base
            for i in range(2, 100):
                suffix = f'_{i}'
                candidate = f'{base[:31-len(suffix)]}{suffix}'
                if candidate not in wb.sheetnames:
                    return candidate
            return base[:28] + '_x'

        def val(row: pd.Series, key: str, default: Any = '') -> Any:
            try:
                v = row.get(key, default)
                if pd.isna(v):
                    return default
                return v
            except Exception:
                return default

        def fmt_mm(value: Any) -> str:
            try:
                return f'{float(value):.0f}'
            except Exception:
                return '0'

        def fmt_t(value_kg: Any) -> str:
            try:
                return f'{float(value_kg) / 1000:.2f}'
            except Exception:
                return '0.00'

        # Farben ähnlich der Vorlage.
        fill_cyan = PatternFill('solid', fgColor='CCFFFF')
        fill_yellow = PatternFill('solid', fgColor='FFFF99')
        fill_gray = PatternFill('solid', fgColor='C0C0C0')
        fill_lightgray = PatternFill('solid', fgColor='E7E6E6')
        fill_white = PatternFill('solid', fgColor='FFFFFF')
        fill_hatch = PatternFill('darkTrellis', fgColor='999999', bgColor='FFFFFF')
        thin = Side(style='thin', color='000000')
        dotted = Side(style='dotted', color='000000')
        border_thin = Border(left=thin, right=thin, top=thin, bottom=thin)
        border_dotted = Border(left=dotted, right=dotted, top=dotted, bottom=dotted)
        font_title = Font(name='Arial', size=13, bold=True)
        font_head = Font(name='Arial', size=9, bold=True)
        font_body = Font(name='Arial', size=8)
        font_small = Font(name='Arial', size=7)

        def style_range(ws, cell_range: str, fill=None, border=None, font=None, align=None):
            for row_cells in ws[cell_range]:
                for cell in row_cells:
                    if fill is not None:
                        cell.fill = fill
                    if border is not None:
                        cell.border = border
                    if font is not None:
                        cell.font = font
                    if align is not None:
                        cell.alignment = align

        def set_box(ws, cell_range: str, fill=None):
            style_range(
                ws,
                cell_range,
                fill=fill,
                border=border_thin,
                font=font_body,
                align=Alignment(horizontal='left', vertical='center', wrap_text=True),
            )

        def write_label(ws, cell: str, label: str, bold: bool = True):
            ws[cell] = label
            ws[cell].font = font_head if bold else font_body
            ws[cell].alignment = Alignment(horizontal='left', vertical='center')

        def set_bsd_matrix_cell(cell, value: Any, is_einlage_row: bool = False):
            """Nur Excel-BSD.

            V84:
            - Bauteil/Bund gelb
            - Einlage weiss, klein
            - Kantholz grau
            """
            txt = str(value or '').strip()
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            if not txt:
                cell.value = ''
                cell.fill = fill_white
                if is_einlage_row:
                    cell.border = Border()
                else:
                    cell.border = border_dotted
                return

            cell.value = txt
            low = txt.lower()
            if is_einlage_row or low.startswith('einlage'):
                cell.font = Font(name='Arial', size=7, bold=False)
                cell.fill = fill_white
                cell.border = Border()
            elif low.startswith('kantholz'):
                cell.font = Font(name='Arial', size=7, bold=False)
                cell.fill = fill_gray
                cell.border = border_dotted
            else:
                cell.font = Font(name='Arial', size=15, bold=True)
                cell.fill = fill_yellow
                cell.border = border_dotted


        def add_styled_bsd_sheet(header: pd.Series, matrix: pd.DataFrame):
            pname = str(val(header, 'Pritsche', 'Pritsche'))
            ws = wb.create_sheet(unique_sheet_name(f'BSD_{pname}'))
            ws.sheet_view.showGridLines = True
            ws.freeze_panes = 'A13'

            # Spaltenbreiten wie breiter Excel-Ladeplan.
            # V84: BSD-Matrix A:F breiter für bessere Lesbarkeit auf Ausdruck.
            widths = {
                'A': 15, 'B': 15, 'C': 15, 'D': 15, 'E': 15, 'F': 15,
                'G': 10, 'H': 10, 'I': 10, 'J': 10, 'K': 10,
                'L': 2, 'M': 14, 'N': 14, 'O': 14, 'P': 14,
            }
            for col, width in widths.items():
                ws.column_dimensions[col].width = width
            for r in range(1, 45):
                ws.row_dimensions[r].height = 18

            # Kopf links.
            ws.merge_cells('A2:B2')
            ws.merge_cells('C2:D2')
            ws.merge_cells('C3:D3')
            set_box(ws, 'A2:D8')
            write_label(ws, 'A2', 'Pritsche:')
            ws['C2'] = pname
            ws['C2'].font = font_title
            ws['C2'].fill = fill_cyan
            ws['C3'] = str(val(header, 'Objekt_Name', '') or val(header, 'Pritschenname', '') or val(header, 'Fuhrenoption', ''))
            ws['C3'].font = font_title
            ws['C3'].fill = fill_yellow
            write_label(ws, 'A4', 'Transport:')
            ws['C4'] = str(val(header, 'Transport_Name', ''))
            ws['C4'].fill = fill_yellow
            write_label(ws, 'A6', 'Decke:')
            ws['C6'] = str(val(header, 'Decke', ''))
            ws['C6'].fill = fill_cyan
            write_label(ws, 'A7', 'Bauabschnitt:')
            ws['C7'] = str(val(header, 'Bauabschnitt', ''))
            ws['C7'].fill = fill_cyan
            write_label(ws, 'A9', 'Sachbearbeiter:')
            ws['C9'] = str(val(header, 'Sachbearbeiter', ''))
            write_label(ws, 'A10', 'Datum:')
            ws['C10'] = str(val(header, 'Datum', _now_europe_zurich().strftime('%d.%m.%Y')))
            set_box(ws, 'A9:D10')

            # Kopf Mitte.
            set_box(ws, 'F2:K12')
            write_label(ws, 'F2', 'Unternehmer:')
            ws.merge_cells('I2:K2')
            ws['I2'] = str(val(header, 'Transport_Name', ''))
            ws['I2'].fill = fill_yellow
            write_label(ws, 'F4', 'Pritschenhöhe:')
            ws['I4'] = fmt_mm(val(header, 'Pritschenhöhe_mm', 0))
            ws['I4'].fill = fill_cyan
            ws['J4'] = 'mm'
            write_label(ws, 'F5', 'Pritschenbreite:')
            ws['I5'] = fmt_mm(val(header, 'Pritschenbreite_mm', 0))
            ws['I5'].fill = fill_cyan
            ws['J5'] = 'mm'
            write_label(ws, 'F7', 'Frachthöhe:')
            ws['I7'] = fmt_mm(val(header, 'Frachthöhe_mm', 0)); ws['J7'] = 'mm'
            write_label(ws, 'F8', 'Höhe (gesamt):')
            ws['I8'] = fmt_mm(val(header, 'Höhe_gesamt_mm', 0)); ws['J8'] = 'mm'
            write_label(ws, 'F9', 'Länge (gesamt):')
            ws['I9'] = fmt_mm(val(header, 'Länge_gesamt_mm', 0)); ws['J9'] = 'mm'
            write_label(ws, 'F10', 'Breite (gesamt):')
            ws['I10'] = fmt_mm(val(header, 'Breite_gesamt_mm', 0)); ws['J10'] = 'mm'
            write_label(ws, 'F11', 'Ladegewicht:')
            ws['I11'] = fmt_t(val(header, 'Ladegewicht_kg', 0)); ws['J11'] = 'to'
            write_label(ws, 'F12', 'Gesamtgewicht inkl. Pritsche:')
            ws['I12'] = fmt_t(val(header, 'Gesamtgewicht_kg', 0)); ws['J12'] = 'to'
            set_box(ws, 'F11:K12')

            # Kontrolle rechts.
            set_box(ws, 'M2:P10')
            ws.merge_cells('M2:P2')
            ws['M2'] = 'Kontrolle Root'
            ws['M2'].font = font_title
            write_label(ws, 'M4', 'Datum / Visum:')
            write_label(ws, 'M7', 'Frachthöhe:')
            write_label(ws, 'M8', 'Überhang vorne:')
            write_label(ws, 'M9', 'Länge (gesamt):')
            write_label(ws, 'M10', 'Überhang hinten:')
            write_label(ws, 'M11', 'Überbreite:')
            set_box(ws, 'M11:P11')
            for r in range(7, 12):
                ws[f'P{r}'] = 'mm'

            # Matrix Kopf.
            start_row = 14
            ws.merge_cells(start_row=13, start_column=1, end_row=13, end_column=4)
            ws.cell(13, 1).value = 'Je 2 Elemente nebeneinander angeordnet'
            ws.cell(13, 1).font = font_head
            ws.cell(13, 1).alignment = Alignment(horizontal='center')

            headers = _bsd_position_cols()
            matrix_col_count = len(headers)
            for idx, h in enumerate(headers, start=1):
                c = ws.cell(start_row, idx)
                c.value = h
                c.font = font_small
                c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
                c.border = border_thin
                c.fill = fill_yellow if 'mittig' in h.lower() or 'ganze' in h.lower() else fill_white
            ws.row_dimensions[start_row].height = 34

            # Etwas leere Rasterfläche oberhalb der tatsächlichen Lagen wie in Vorlage.
            # Nur Excel-BSD: Einlage 40 wird in die vorherige Bundzelle derselben Spalte geschrieben.
            data_row = start_row + 1
            _tmp_bsd_cols, _tmp_bsd_rows = _bsd_display_matrix_rows(matrix)
            max_rows = max(18, len(_tmp_bsd_rows) + 8)
            for r in range(data_row, data_row + max_rows):
                for c in range(1, matrix_col_count + 1):
                    ws.cell(r, c).border = border_dotted
                    ws.cell(r, c).font = font_small
                    ws.cell(r, c).alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
                    ws.cell(r, c).fill = fill_white

            # Matrixdaten an den unteren Teil setzen.
            # Nur Excel-BSD geändert:
            # Variante B: Einlageholz als kleine Zusatzzeile direkt unter dem Bundblock.
            _bsd_cols, _bsd_rows = _bsd_display_matrix_rows(matrix)
            write_start = data_row + max(0, max_rows - len(_bsd_rows) - 1)
            data_write_start = write_start
            data_write_end = write_start + len(_bsd_rows) - 1
            if _bsd_rows:
                prev_row_had_einlage = False
                for i, row_values in enumerate(_bsd_rows, start=write_start):
                    multiline = any('\n' in str(v or '') for v in row_values)
                    is_einlage_row = _bsd_excel_is_einlage_row(row_values)
                    for c, value in enumerate(row_values, start=1):
                        cell = ws.cell(i, c)
                        set_bsd_matrix_cell(cell, value, is_einlage_row=is_einlage_row)
                    if is_einlage_row:
                        ws.row_dimensions[i].height = 11
                    else:
                        ws.row_dimensions[i].height = 32 if multiline else 26

            # Ladehöhe/Statuszeile.
            footer_row = data_row + max_rows
            ws.cell(footer_row, 1).value = 'Ladehöhe:'
            ws.cell(footer_row, 1).font = font_head
            for c in range(2, 5):
                ws.cell(footer_row, c).value = fmt_mm(val(header, 'Frachthöhe_mm', 0))
            ws.merge_cells(start_row=footer_row, start_column=5, end_row=footer_row, end_column=8)
            ws.cell(footer_row, 5).value = f"Gesamtgewicht ca.: {fmt_t(val(header, 'Gesamtgewicht_kg', val(header, 'Ladegewicht_kg', 0)))} Tonnen"
            ws.cell(footer_row, 5).font = font_head
            ws.cell(footer_row, 9).value = fmt_mm(val(header, 'Höhe_gesamt_mm', 0))
            ws.cell(footer_row, 10).value = fmt_mm(val(header, 'Breite_gesamt_mm', 0))
            ws.cell(footer_row, 11).value = fmt_mm(val(header, 'Länge_gesamt_mm', 0))
            style_range(ws, f'A{footer_row}:K{footer_row}', fill=fill_gray, border=border_thin, font=font_small, align=Alignment(horizontal='center'))

            # Graue Ladehöhen-Kästchen.
            box_top = footer_row + 1
            for c1, c2 in [(2, 2), (9, 9)]:
                ws.merge_cells(start_row=box_top, start_column=c1, end_row=box_top + 2, end_column=c2)
                cell = ws.cell(box_top, c1)
                cell.value = fmt_mm(val(header, 'Frachthöhe_mm', 0))
                cell.fill = fill_gray
                cell.border = border_thin
                cell.alignment = Alignment(horizontal='center', vertical='top')

            # Untere Bereiche.
            lower_top = footer_row + 4
            ws.merge_cells(start_row=lower_top, start_column=1, end_row=lower_top, end_column=4)
            ws.cell(lower_top, 1).value = 'Zusätzliches Verlade-Material:'
            ws.cell(lower_top, 1).font = font_head
            ws.merge_cells(start_row=lower_top, start_column=6, end_row=lower_top, end_column=11)
            ws.cell(lower_top, 6).value = 'Bemerkungen:'
            ws.cell(lower_top, 6).font = font_head
            for r in range(lower_top, lower_top + 7):
                for c in range(1, 12):
                    ws.cell(r, c).border = border_thin if r == lower_top else border_dotted

            # Gewichtsetikette rechts unten.
            ws.merge_cells(start_row=15, start_column=13, end_row=footer_row + 3, end_column=16)
            ws.cell(15, 13).fill = fill_hatch
            ws.cell(15, 13).border = border_thin
            ws.merge_cells(start_row=footer_row + 4, start_column=13, end_row=footer_row + 4, end_column=16)
            ws.cell(footer_row + 4, 13).value = 'Gewichts-Etikette:'
            ws.cell(footer_row + 4, 13).font = font_head
            ws.cell(footer_row + 4, 13).alignment = Alignment(horizontal='center')
            ws.merge_cells(start_row=footer_row + 5, start_column=13, end_row=lower_top + 6, end_column=16)
            ws.cell(footer_row + 5, 13).fill = fill_hatch
            ws.cell(footer_row + 5, 13).border = border_thin

            # Logo im Pritschenzettel einfügen, falls vorhanden.
            if logo_bytes:
                try:
                    from openpyxl.drawing.image import Image as XLImage
                    if not hasattr(wb, '_verladeplan_excel_logo_buffers'):
                        wb._verladeplan_excel_logo_buffers = []
                    img_buf = io.BytesIO(logo_bytes)
                    wb._verladeplan_excel_logo_buffers.append(img_buf)
                    img = XLImage(img_buf)
                    img.width = 120
                    img.height = 85
                    ws.add_image(img, f'M{max(15, footer_row - 6)}')
                except Exception:
                    pass

            # Rahmen / allgemeine Formatierung.
            for row in ws.iter_rows(min_row=1, max_row=lower_top + 6, min_col=1, max_col=16):
                for cell in row:
                    if cell.font == Font():
                        cell.font = font_body

            # Nur Excel-BSD:
            # Alle übrigen beschrifteten Bereiche 13 pt.
            # Matrix-Bauteile bleiben 15 pt, Einlage-Zusatzzeile bleibt 7 pt.
            try:
                from copy import copy as _copy_font
                for row in ws.iter_rows(min_row=1, max_row=lower_top + 6, min_col=1, max_col=16):
                    for cell in row:
                        if cell.value is None or str(cell.value).strip() == '':
                            continue
                        in_matrix_data = (
                            1 <= int(cell.column) <= 6
                            and int(data_write_start) <= int(cell.row) <= int(data_write_end)
                        )
                        if in_matrix_data:
                            continue
                        new_font = _copy_font(cell.font)
                        new_font.sz = 13
                        if not new_font.name:
                            new_font.name = 'Arial'
                        cell.font = new_font
            except Exception:
                pass

            ws.page_setup.orientation = 'landscape'
            ws.page_setup.paperSize = ws.PAPERSIZE_A3
            ws.page_margins.left = 0.25
            ws.page_margins.right = 0.25
            ws.page_margins.top = 0.25
            ws.page_margins.bottom = 0.25
            ws.print_area = f'A1:P{lower_top + 6}'
            ws.sheet_properties.pageSetUpPr.fitToPage = True
            ws.page_setup.fitToWidth = 1
            ws.page_setup.fitToHeight = 1


        def _loaded_bundles_for_platform(platform: pd.Series) -> pd.DataFrame:
            """Geladene Bunde einer Pritsche, sauber sortiert."""
            pname = str(val(platform, 'Pritsche', ''))
            loaded = placements_df[placements_df['Pritsche'].astype(str) == pname].copy() if placements_df is not None and not placements_df.empty else pd.DataFrame()
            if loaded.empty:
                return pd.DataFrame()
            loaded = loaded[loaded.get('Typ', pd.Series(dtype=str)).astype(str) == 'Bund'].copy()
            if loaded.empty:
                return pd.DataFrame()
            for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg']:
                if col in loaded.columns:
                    loaded[col] = pd.to_numeric(loaded[col], errors='coerce').fillna(0.0)
            loaded['_bund_sort'] = loaded.get('Einheit_ID', pd.Series(dtype=str)).apply(_natural_sort_text)
            return loaded.sort_values(['_bund_sort', 'Z_mm', 'X_mm', 'Y_mm'], kind='stable')

        def _bundle_companion_rows_for_bundle(brow: pd.Series, platform: pd.Series) -> List[List[Any]]:
            """Zeilen für einen einzelnen Bund-Begleitzettel A:K."""
            pname = str(val(platform, 'Pritsche', ''))
            eff_length = safe_number(platform.get('Länge_mm')) + safe_number(platform.get('Überhang_vorne_mm')) + safe_number(platform.get('Überhang_hinten_mm'))
            platform_width = safe_number(platform.get('Breite_mm'))
            bund_id = _bundle_display_tag(brow)
            count = max(1, int(safe_number(brow.get('Anzahl_Bauteile'), 1)))
            labels = _split_bsd_text_list(brow.get('Bauteile_Liste', ''), brow.get('Bauteile', brow.get('Ansicht_Liste', '')))
            if not labels:
                labels = _split_bsd_text_list(brow.get('Ansicht_Liste', ''), brow.get('Bauteile', ''))
            if not labels:
                labels = [bund_id]
            labels = (labels + [labels[-1]] * count)[:count]
            lengths = _split_bsd_number_list(brow.get('Einzellängen_mm', ''), count, brow.get('Länge_mm', 0), 0.0)
            widths = _split_bsd_number_list(brow.get('Einzelbreiten_mm', ''), count, brow.get('Breite_mm', 0), 0.0)
            heights = _split_bsd_number_list(brow.get('Einzelhöhen_mm', ''), count, brow.get('Höhe_mm', 0), safe_number(brow.get('Einlage_allgemein_mm'), 0.0))
            slots = _position_slots_for_bsd(brow, eff_length, platform_width, front_at_x_max=front_at_x_max, left_at_y_max=left_at_y_max)
            position = ' / '.join(slots)
            weight_each = safe_number(brow.get('Gewicht_kg'), 0.0) / count if count else safe_number(brow.get('Gewicht_kg'), 0.0)
            internal_spacer = safe_number(brow.get('Einlage_allgemein_mm'), 0.0)
            rows_out: List[List[Any]] = []
            _, _, centered_bottom = member_contact_faces(brow)
            members = (expand_bundle_display_rows(pd.DataFrame([brow]), center_bottom=True)
                       if centered_bottom else pd.DataFrame())
            for idx in range(count):
                remark = _format_label_value(brow.get('Bund_Attribute', ''))
                if centered_bottom and len(members) == count:
                    member = members.iloc[count - 1 - idx]
                    dx = safe_number(member.get('X_mm')) - safe_number(brow.get('X_mm'))
                    dy = safe_number(member.get('Y_mm')) - safe_number(brow.get('Y_mm'))
                    remark = ' / '.join(filter(None, [remark, f'BUND MITTIG · Versatz X {dx:g} / Y {dy:g} mm']))
                rows_out.append([
                    bund_id,
                    labels[idx] if idx < len(labels) else '',
                    idx + 1,
                    pname,
                    position,
                    round(safe_number(lengths[idx] if idx < len(lengths) else brow.get('Länge_mm', 0)), 0),
                    round(safe_number(widths[idx] if idx < len(widths) else brow.get('Breite_mm', 0)), 0),
                    round(safe_number(heights[idx] if idx < len(heights) else brow.get('Höhe_mm', 0)), 0),
                    round(weight_each, 1),
                    round(internal_spacer, 0) if internal_spacer > 0 and idx < count - 1 else '',
                    remark,
                ])
            return rows_out

        def add_bundle_companion_sheets(header: pd.Series, platform: pd.Series):
            """Kleiner Bund-Begleitzettel je Bund, nur A:K."""
            pname = str(val(header, 'Pritsche', 'Pritsche'))
            loaded_bundles = _loaded_bundles_for_platform(platform)
            if loaded_bundles.empty:
                return

            for _, brow in loaded_bundles.iterrows():
                bund_id = _bundle_display_tag(brow)
                ws = wb.create_sheet(unique_sheet_name(f'{bund_id}_{pname}'))
                ws.sheet_view.showGridLines = True
                widths = {'A': 11, 'B': 18, 'C': 10, 'D': 14, 'E': 18, 'F': 11, 'G': 11, 'H': 11, 'I': 12, 'J': 12, 'K': 30}
                for col, width in widths.items():
                    ws.column_dimensions[col].width = width
                for r in range(1, 80):
                    ws.row_dimensions[r].height = 18

                ws.merge_cells('A1:K1')
                ws['A1'] = f'Bund-Begleitzettel - {bund_id}'
                ws['A1'].font = Font(name='Arial', size=14, bold=True)
                ws['A1'].fill = fill_lightgray
                ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
                style_range(ws, 'A1:K1', border=border_thin)

                info = [
                    ('A2', 'Objekt / Datei:', 'C2', str(val(header, 'Objekt_Name', ''))),
                    ('A3', 'Transport:', 'C3', str(val(header, 'Transport_Name', ''))),
                    ('A4', 'Datum:', 'C4', str(val(header, 'Datum', _now_europe_zurich().strftime('%d.%m.%Y')))),
                    ('A5', 'Bund-Attribute:', 'C5', _format_label_value(brow.get('Bund_Attribute', ''))),
                    ('F2', 'Fuhre:', 'H2', str(val(header, 'Fuhre_Nr', ''))),
                    ('F3', 'Pritsche:', 'H3', pname),
                    ('F4', 'Bund:', 'H4', bund_id),
                    ('F5', 'Gewicht Bund:', 'H5', f"{safe_number(brow.get('Gewicht_kg'), 0.0):.0f} kg"),
                ]
                set_box(ws, 'A2:K5')
                for lab_cell, lab, val_cell, value in info:
                    write_label(ws, lab_cell, lab)
                    ws[val_cell] = value
                    ws[val_cell].fill = fill_cyan if val_cell in ['C2', 'C3', 'H2', 'H3', 'H4'] else fill_white
                    ws[val_cell].alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)

                header_row = 7
                headers = ['Bund', 'Bauteil', 'Reihenfolge', 'Pritsche', 'BSD-Position', 'Länge mm', 'Breite mm', 'Höhe mm', 'kg ca.', 'Einlage mm', 'Bemerkung / Attribute']
                for ci, h in enumerate(headers, start=1):
                    cell = ws.cell(header_row, ci)
                    cell.value = h
                    cell.font = font_head
                    cell.fill = fill_yellow
                    cell.border = border_thin
                    cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
                ws.row_dimensions[header_row].height = 24

                data_rows = _bundle_companion_rows_for_bundle(brow, platform)
                start_row = header_row + 1
                for ri, row_values in enumerate(data_rows, start=start_row):
                    for ci, value in enumerate(row_values, start=1):
                        cell = ws.cell(ri, ci)
                        cell.value = value
                        cell.font = font_body
                        cell.border = border_dotted
                        cell.alignment = Alignment(horizontal='center' if ci != 11 else 'left', vertical='center', wrap_text=True)
                    ws.cell(ri, 1).font = Font(name='Arial', size=9, bold=True)
                    if 'UNTEN MITTIG' in str(row_values[10]):
                        ws.row_dimensions[ri].height = 40
                for c in range(6, 11):
                    for r in range(start_row, start_row + len(data_rows)):
                        ws.cell(r, c).number_format = '0'

                end_row = start_row + len(data_rows) + 2
                ws.merge_cells(start_row=end_row, start_column=1, end_row=end_row + 1, end_column=11)
                ws.cell(end_row, 1).value = 'Hinweis: Dieser Begleitzettel gehört genau zu einem Bund. Im Pritschenplan/BSD kann optional nur die Bundnummer angezeigt werden.'
                ws.cell(end_row, 1).font = font_small
                ws.cell(end_row, 1).alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)
                ws.print_area = f'A1:K{end_row + 1}'

                ws.page_setup.orientation = 'landscape'
                ws.page_setup.paperSize = ws.PAPERSIZE_A4
                ws.page_margins.left = 0.25
                ws.page_margins.right = 0.25
                ws.page_margins.top = 0.25
                ws.page_margins.bottom = 0.25
                ws.sheet_properties.pageSetUpPr.fitToPage = True
                ws.page_setup.fitToWidth = 1
                ws.page_setup.fitToHeight = 0

        def add_visual_view_sheet(header: pd.Series):
            """Erzeugt pro Pritsche ein zusätzliches Excel-Blatt mit grafischen Ansichten.

            Dieses Blatt ersetzt die bisherige PDF-Ansicht in der Hauptausgabe:
            Seitenansicht, Rückansicht, Draufsicht und Vorderansicht werden als
            Bilder in Excel eingebettet. Der kleine BSD-/Pritschenzettel bleibt
            zusätzlich als eigenes Blatt erhalten.
            """
            pname = str(val(header, 'Pritsche', 'Pritsche'))
            ws = wb.create_sheet(unique_sheet_name(f'Ansicht_{pname}'))
            ws.sheet_view.showGridLines = False

            # Layout A3 Querformat.
            for col_idx in range(1, 19):
                ws.column_dimensions[get_column_letter(col_idx)].width = 10
            for row_idx in range(1, 67):
                ws.row_dimensions[row_idx].height = 18

            ws.merge_cells('A1:R1')
            ws['A1'] = f'Pritschenplan / Ansichten - {pname}'
            ws['A1'].font = Font(name='Arial', size=16, bold=True)
            ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
            ws['A1'].fill = fill_lightgray
            style_range(ws, 'A1:R1', border=border_thin)

            # Linker Kopfbereich.
            set_box(ws, 'A3:F10')
            write_label(ws, 'A3', 'Objekt:')
            ws.merge_cells('C3:F3')
            ws['C3'] = str(val(header, 'Objekt_Name', ''))
            write_label(ws, 'A4', 'Transport:')
            ws.merge_cells('C4:F4')
            ws['C4'] = str(val(header, 'Transport_Name', '') or val(header, 'Fuhrenoption', ''))
            write_label(ws, 'A5', 'Pritsche:')
            ws.merge_cells('C5:F5')
            ws['C5'] = pname
            ws['C5'].fill = fill_cyan
            write_label(ws, 'A6', 'Decke:')
            ws.merge_cells('C6:F6')
            ws['C6'] = str(val(header, 'Decke', ''))
            write_label(ws, 'A7', 'Bauabschnitt:')
            ws.merge_cells('C7:F7')
            ws['C7'] = str(val(header, 'Bauabschnitt', ''))
            write_label(ws, 'A8', 'Sachbearbeiter:')
            ws.merge_cells('C8:F8')
            ws['C8'] = str(val(header, 'Sachbearbeiter', ''))
            write_label(ws, 'A9', 'Datum:')
            ws.merge_cells('C9:F9')
            ws['C9'] = str(val(header, 'Datum', _now_europe_zurich().strftime('%d.%m.%Y')))

            # Rechter Infoblock ähnlich PDF-Vorlage.
            set_box(ws, 'H3:R10')
            ws.merge_cells('H3:R3')
            ws['H3'] = 'Info Pritsche'
            ws['H3'].font = font_title
            ws['H3'].alignment = Alignment(horizontal='center')
            fields = [
                ('H4', 'Gewicht:', 'K4', fmt_t(val(header, 'Ladegewicht_kg', 0)), 'L4', 'to'),
                ('H5', 'Breite:', 'K5', fmt_mm(val(header, 'Breite_gesamt_mm', 0)), 'L5', 'mm'),
                ('H6', 'Höhe:', 'K6', fmt_mm(val(header, 'Frachthöhe_mm', 0)), 'L6', 'mm'),
                ('H7', 'Länge:', 'K7', fmt_mm(val(header, 'Länge_gesamt_mm', 0)), 'L7', 'mm'),
                ('H8', 'Max. Breite:', 'K8', fmt_mm(val(header, 'Pritschenbreite_mm', 0)), 'L8', 'mm'),
                ('H9', 'Max. Ladehöhe:', 'K9', fmt_mm(val(header, 'Pritschenhöhe_mm', 0)), 'L9', 'mm'),
                ('H10', 'Warnungen:', 'K10', str(val(header, 'Warnungen', 0)), 'L10', ''),
            ]
            for lab_cell, lab, val_cell, value, unit_cell, unit in fields:
                write_label(ws, lab_cell, lab)
                ws[val_cell] = value
                ws[val_cell].font = font_head
                ws[val_cell].alignment = Alignment(horizontal='right')
                ws[unit_cell] = unit

            # Plattformdaten und Verladedaten.
            platform_match = platforms_df[platforms_df['Pritsche'].astype(str) == pname] if platforms_df is not None and not platforms_df.empty else pd.DataFrame()
            if platform_match.empty:
                ws['A13'] = 'Keine Pritschendaten für grafische Ansicht vorhanden.'
                return
            platform_row = platform_match.iloc[0]
            loaded = placements_df[placements_df['Pritsche'].astype(str) == pname].copy() if placements_df is not None and not placements_df.empty else pd.DataFrame()
            if not loaded.empty:
                loaded = loaded[loaded['X_mm'].notna() & loaded['Y_mm'].notna() & loaded['Z_mm'].notna()].copy()

            def make_view_png(view: str, title: str) -> Optional[io.BytesIO]:
                try:
                    import matplotlib
                    matplotlib.use('Agg')
                    import matplotlib.pyplot as plt
                    from matplotlib.patches import Rectangle
                except Exception:
                    return None

                eff_length = safe_number(platform_row.get('Länge_mm')) + safe_number(platform_row.get('Überhang_vorne_mm')) + safe_number(platform_row.get('Überhang_hinten_mm'))
                width = safe_number(platform_row.get('Breite_mm'))
                max_height = safe_number(platform_row.get('Max_Höhe_mm'))
                base_wood = safe_number(platform_row.get('Kantholz_erste_Lage_mm'))
                used_length = safe_number(val(header, 'Länge_gesamt_mm', 0))
                used_width = safe_number(val(header, 'Breite_gesamt_mm', 0))
                used_height = safe_number(val(header, 'Frachthöhe_mm', 0))

                fig, ax = plt.subplots(figsize=(7.1, 3.0), dpi=160)
                ax.set_title(title, fontsize=10, fontweight='bold', pad=6)
                ax.grid(True, linewidth=0.25, alpha=0.35)
                ax.tick_params(labelsize=7)
                ax.set_facecolor('#fbfbfb')

                if view == 'top':
                    ax.set_xlabel('Länge X (mm)', fontsize=7)
                    ax.set_ylabel('Breite Y (mm)', fontsize=7)
                    ax.add_patch(Rectangle((0, 0), eff_length, width, fill=False, edgecolor='black', linestyle='--', linewidth=1.5))
                    for _, row in loaded.iterrows():
                        x0 = safe_number(row.get('X_mm'))
                        y0 = safe_number(row.get('Y_mm'))
                        lx = safe_number(row.get('Länge_mm'))
                        by = safe_number(row.get('Breite_mm'))
                        ax.add_patch(Rectangle((x0, y0), lx, by, facecolor='#c9d6df', edgecolor='black', linewidth=0.5))
                        label = _view_label(row).replace('<br>', '\n')
                        ax.text(x0 + lx / 2, y0 + by / 2, label, ha='center', va='center', fontsize=5.5)
                    ax.set_xlim(0, max(eff_length, 1))
                    ax.set_ylim(0, max(width, 1))

                elif view == 'side':
                    ax.set_xlabel('Länge X (mm)', fontsize=7)
                    ax.set_ylabel('Höhe Z (mm)', fontsize=7)
                    ax.add_patch(Rectangle((0, 0), eff_length, max_height, fill=False, edgecolor='black', linestyle='--', linewidth=1.5))
                    ax.plot([0, eff_length], [0, 0], color='black', linewidth=2)
                    if base_wood > 0:
                        ax.plot([0, eff_length], [base_wood, base_wood], color='black', linestyle=':', linewidth=0.8)
                        ax.text(eff_length * 0.01, base_wood + 8, f'Kantholz {base_wood:.0f}', fontsize=6, va='bottom')
                    for _, row in loaded.iterrows():
                        x0 = safe_number(row.get('X_mm'))
                        z0 = safe_number(row.get('Z_mm'))
                        lx = safe_number(row.get('Länge_mm'))
                        hz = safe_number(row.get('Höhe_mm'))
                        ax.add_patch(Rectangle((x0, z0), lx, hz, facecolor='#c9d6df', edgecolor='black', linewidth=0.5))
                        label = _view_label(row).replace('<br>', '\n')
                        ax.text(x0 + lx / 2, z0 + hz / 2, label, ha='center', va='center', fontsize=5.5)
                    ax.set_xlim(0, max(eff_length, 1))
                    ax.set_ylim(0, max(max_height, used_height, 1))

                elif view in ('back', 'front'):
                    ax.set_xlabel('Breite Y (mm)', fontsize=7)
                    ax.set_ylabel('Höhe Z (mm)', fontsize=7)
                    ax.add_patch(Rectangle((0, 0), width, max_height, fill=False, edgecolor='black', linestyle='--', linewidth=1.5))
                    ax.plot([0, width], [0, 0], color='black', linewidth=2)
                    if base_wood > 0:
                        ax.plot([0, width], [base_wood, base_wood], color='black', linestyle=':', linewidth=0.8)
                    for _, row in loaded.iterrows():
                        y = safe_number(row.get('Y_mm'))
                        z0 = safe_number(row.get('Z_mm'))
                        by = safe_number(row.get('Breite_mm'))
                        hz = safe_number(row.get('Höhe_mm'))
                        x0 = width - y - by if view == 'front' else y
                        ax.add_patch(Rectangle((x0, z0), by, hz, facecolor='#c9d6df', edgecolor='black', linewidth=0.5))
                        label = _view_label(row).replace('<br>', '\n')
                        ax.text(x0 + by / 2, z0 + hz / 2, label, ha='center', va='center', fontsize=5.5)
                    ax.set_xlim(0, max(width, 1))
                    ax.set_ylim(0, max(max_height, used_height, 1))
                    if view == 'front':
                        ax.text(width * 0.5, max(max_height, used_height, 1) * 0.98, 'Vorne', ha='center', va='top', fontsize=7)
                    else:
                        ax.text(width * 0.5, max(max_height, used_height, 1) * 0.98, 'Hinten', ha='center', va='top', fontsize=7)

                dim_text = f'Belegt: L {used_length:.0f} mm / B {used_width:.0f} mm / H {used_height:.0f} mm'
                ax.text(0.01, -0.18, dim_text, transform=ax.transAxes, fontsize=7, ha='left', va='top')
                fig.tight_layout(pad=1.0)
                buf = io.BytesIO()
                fig.savefig(buf, format='png', bbox_inches='tight')
                plt.close(fig)
                buf.seek(0)
                return buf

            try:
                from openpyxl.drawing.image import Image as XLImage
            except Exception:
                ws['A13'] = 'Grafische Excel-Ansichten konnten nicht eingebettet werden, weil Pillow fehlt.'
                ws['A14'] = 'Installieren: pip install pillow matplotlib'
                return

            if not hasattr(wb, '_verladeplan_image_buffers'):
                wb._verladeplan_image_buffers = []

            view_defs = [
                ('B13', 'B14', 'side', 'Seitenansicht'),
                ('K13', 'K14', 'back', 'Rückansicht'),
                ('B36', 'B37', 'top', 'Draufsicht'),
                ('K36', 'K37', 'front', 'Vorderansicht'),
            ]
            for title_anchor, image_anchor, view, title in view_defs:
                ws[title_anchor] = title
                ws[title_anchor].font = font_head
                ws[title_anchor].alignment = Alignment(horizontal='center')
                img_buf = make_view_png(view, f'{title} - {pname}')
                if img_buf is None:
                    ws[image_anchor] = 'Grafik nicht erzeugt. Installieren: pip install matplotlib pillow'
                    continue
                wb._verladeplan_image_buffers.append(img_buf)
                img = XLImage(img_buf)
                img.width = 560
                img.height = 240
                ws.add_image(img, image_anchor)

            # Kurze Legende / Hinweise.
            ws.merge_cells('A61:R62')
            ws['A61'] = 'Hinweis: Dieses Blatt enthält die grafischen Verladeansichten für die Pritsche. Die kleinen Ladeplan-BSD/Pritschenzettel bleiben als separate BSD-Blätter erhalten.'
            ws['A61'].font = font_small
            ws['A61'].alignment = Alignment(horizontal='left', vertical='top', wrap_text=True)

            ws.page_setup.orientation = 'landscape'
            ws.page_setup.paperSize = ws.PAPERSIZE_A3
            ws.page_margins.left = 0.25
            ws.page_margins.right = 0.25
            ws.page_margins.top = 0.25
            ws.page_margins.bottom = 0.25
            ws.print_area = 'A1:R62'
            ws.sheet_properties.pageSetUpPr.fitToPage = True
            ws.page_setup.fitToWidth = 1
            ws.page_setup.fitToHeight = 1

        if bsd_header_df is not None and not bsd_header_df.empty and bsd_matrix_df is not None and not bsd_matrix_df.empty:
            for _, header in bsd_header_df.iterrows():
                pname = str(val(header, 'Pritsche', ''))
                matrix = bsd_matrix_df[bsd_matrix_df['Pritsche'].astype(str) == pname].copy()
                add_styled_bsd_sheet(header, matrix)
                if bundle_overview_only and platforms_df is not None and not platforms_df.empty:
                    platform_match = platforms_df[platforms_df['Pritsche'].astype(str) == pname].copy()
                    if not platform_match.empty:
                        add_bundle_companion_sheets(header, platform_match.iloc[0])

        if 'Hinweis' in wb.sheetnames and len(wb.sheetnames) > 1:
            wb.remove(wb['Hinweis'])

        # Verbleibende Blätter etwas lesbarer machen.
        for ws in wb.worksheets:
            if ws.title.startswith('BSD_') or ws.title.startswith('Ansicht_'):
                continue
            for col in ws.columns:
                max_len = 0
                col_letter = get_column_letter(col[0].column)
                for cell in col[:50]:
                    try:
                        max_len = max(max_len, len(str(cell.value)) if cell.value is not None else 0)
                    except Exception:
                        pass
                ws.column_dimensions[col_letter].width = min(max(max_len + 2, 10), 40)
            if ws.max_row >= 1:
                for cell in ws[1]:
                    cell.font = font_head
                    cell.fill = fill_lightgray
                    cell.border = border_thin

    return output.getvalue()


def _view_label(row: pd.Series) -> str:
    label = _format_label_value(row.get('Ansicht_Label'))
    if not label:
        label = _format_label_value(row.get('Bauteile'))
    if not label:
        label = _format_label_value(row.get('Einheit_ID'))
    if str(row.get('Typ', '')).strip() == 'Bund':
        liste = _split_bsd_text_list(row.get('Ansicht_Liste', ''), label)
        if liste:
            # Bunde in der App ebenfalls untereinander darstellen.
            return '<br>'.join(str(v) for v in liste)
        return str(label).replace(', ', '<br>')
    return str(label)


def draw_loading_view(placements_df: pd.DataFrame, platforms_df: pd.DataFrame, platform_name: str, view: str) -> go.Figure:
    """Zeichnet Draufsicht, Seitenansicht oder Rückansicht der ausgewählten Pritsche.

    Wichtig: Plotly skaliert Achsen nicht zuverlässig nur anhand von Shapes.
    Deshalb werden die Achsbereiche hier fest gesetzt, damit die Rechtecke sichtbar sind.
    """
    platform_match = platforms_df[platforms_df['Pritsche'].astype(str) == str(platform_name)]
    fig = go.Figure()

    title_prefix = {
        'top': 'Draufsicht',
        'side': 'Seitenansicht',
        'back': 'Rückansicht',
        'front': 'Vorderansicht',
    }.get(view, 'Ansicht')

    if platform_match.empty:
        fig.update_layout(
            title=f'{title_prefix} - keine Pritsche gefunden',
            height=450,
            margin=dict(l=20, r=20, t=50, b=20),
        )
        fig.add_annotation(text='Keine Pritschendaten vorhanden', x=0.5, y=0.5, xref='paper', yref='paper', showarrow=False)
        return fig

    platform_row = platform_match.iloc[0]
    base_length = float(platform_row['Länge_mm'])
    over_front = float(platform_row.get('Überhang_vorne_mm', 0) or 0)
    over_back = float(platform_row.get('Überhang_hinten_mm', 0) or 0)
    eff_length = base_length + over_front + over_back
    platform_x0 = over_back
    platform_x1 = over_back + base_length
    width = float(platform_row['Breite_mm'])
    max_height = float(platform_row['Max_Höhe_mm'])
    base_wood = float(platform_row.get('Kantholz_erste_Lage_mm', 0) or 0)

    loaded = placements_df[placements_df['Pritsche'].astype(str) == str(platform_name)].copy()
    loaded = loaded[loaded['X_mm'].notna() & loaded['Y_mm'].notna() & loaded['Z_mm'].notna()].copy()

    # Unsichtbarer Punkt erzwingt, dass Plotly die Grafikfläche überhaupt aufspannt.
    fig.add_trace(go.Scatter(x=[0], y=[0], mode='markers', marker=dict(size=1, opacity=0), hoverinfo='skip', showlegend=False))

    if view == 'top':
        fig.update_layout(
            title=f'{title_prefix} - {platform_name}',
            xaxis_title='Länge X (mm)',
            yaxis_title='Breite Y (mm)',
        )
        # Zulässiger Ladebereich inkl. Überstand = gestrichelt.
        fig.add_shape(type='rect', x0=0, y0=0, x1=eff_length, y1=width, line=dict(width=2, dash='dash'))
        # Echte Pritsche ohne Überstand = durchgezogen.
        fig.add_shape(type='rect', x0=platform_x0, y0=0, x1=platform_x1, y1=width, line=dict(width=2))
        if over_back > 0:
            fig.add_annotation(x=over_back / 2, y=width * 0.05, text='Überstand hinten', showarrow=False, font=dict(size=9))
        if over_front > 0:
            fig.add_annotation(x=platform_x1 + over_front / 2, y=width * 0.05, text='Überstand vorne', showarrow=False, font=dict(size=9))
        for _, row in loaded.iterrows():
            x0, y0 = float(row['X_mm']), float(row['Y_mm'])
            x1, y1 = x0 + float(row['Länge_mm']), y0 + float(row['Breite_mm'])
            fig.add_shape(type='rect', x0=x0, y0=y0, x1=x1, y1=y1, line=dict(width=1), fillcolor='rgba(100,100,100,0.28)')
            fig.add_annotation(x=(x0 + x1) / 2, y=(y0 + y1) / 2, text=_view_label(row), showarrow=False, font=dict(size=10))
        fig.update_xaxes(range=[0, max(eff_length, 1)], constrain='domain')
        fig.update_yaxes(range=[0, max(width, 1)], scaleanchor='x', scaleratio=1)

    elif view == 'side':
        fig.update_layout(
            title=f'{title_prefix} - {platform_name}',
            xaxis_title='Länge X (mm)',
            yaxis_title='Höhe Z (mm)',
        )
        # Zulässiger Ladebereich inkl. Überstand = gestrichelt.
        fig.add_shape(type='rect', x0=0, y0=0, x1=eff_length, y1=max_height, line=dict(width=2, dash='dash'))
        # Echte Pritsche ohne Überstand = durchgezogen.
        fig.add_shape(type='rect', x0=platform_x0, y0=0, x1=platform_x1, y1=max_height, line=dict(width=2))
        if over_back > 0:
            fig.add_annotation(x=over_back / 2, y=max_height * 0.06, text='Überstand hinten', showarrow=False, font=dict(size=9))
        if over_front > 0:
            fig.add_annotation(x=platform_x1 + over_front / 2, y=max_height * 0.06, text='Überstand vorne', showarrow=False, font=dict(size=9))
        if base_wood > 0:
            fig.add_shape(type='line', x0=0, y0=base_wood, x1=eff_length, y1=base_wood, line=dict(width=1, dash='dot'))
        for _, row in loaded.iterrows():
            x0, z0 = float(row['X_mm']), float(row['Z_mm'])
            x1, z1 = x0 + float(row['Länge_mm']), z0 + float(row['Höhe_mm'])
            fig.add_shape(type='rect', x0=x0, y0=z0, x1=x1, y1=z1, line=dict(width=1), fillcolor='rgba(100,100,100,0.28)')
            fig.add_annotation(x=(x0 + x1) / 2, y=(z0 + z1) / 2, text=_view_label(row), showarrow=False, font=dict(size=10))
        fig.update_xaxes(range=[0, max(eff_length, 1)], constrain='domain')
        fig.update_yaxes(range=[0, max(max_height, 1)])

    elif view == 'back':
        fig.update_layout(
            title=f'{title_prefix} - {platform_name}',
            xaxis_title='Breite Y (mm)',
            yaxis_title='Höhe Z (mm)',
        )
        fig.add_shape(type='rect', x0=0, y0=0, x1=width, y1=max_height, line=dict(width=2, dash='dash'))
        if base_wood > 0:
            fig.add_shape(type='line', x0=0, y0=base_wood, x1=width, y1=base_wood, line=dict(width=1, dash='dot'))
        for _, row in loaded.iterrows():
            y0, z0 = float(row['Y_mm']), float(row['Z_mm'])
            y1, z1 = y0 + float(row['Breite_mm']), z0 + float(row['Höhe_mm'])
            fig.add_shape(type='rect', x0=y0, y0=z0, x1=y1, y1=z1, line=dict(width=1), fillcolor='rgba(100,100,100,0.28)')
            fig.add_annotation(x=(y0 + y1) / 2, y=(z0 + z1) / 2, text=_view_label(row), showarrow=False, font=dict(size=10))
        fig.update_xaxes(range=[0, max(width, 1)], constrain='domain')
        fig.update_yaxes(range=[0, max(max_height, 1)])

    else:
        # Vorderansicht: gleiche Projektion wie Rückansicht, aber links/rechts gespiegelt.
        fig.update_layout(
            title=f'{title_prefix} - {platform_name}',
            xaxis_title='Breite Y gespiegelt (mm)',
            yaxis_title='Höhe Z (mm)',
        )
        fig.add_shape(type='rect', x0=0, y0=0, x1=width, y1=max_height, line=dict(width=2, dash='dash'))
        if base_wood > 0:
            fig.add_shape(type='line', x0=0, y0=base_wood, x1=width, y1=base_wood, line=dict(width=1, dash='dot'))
        for _, row in loaded.iterrows():
            y0_raw, z0 = float(row['Y_mm']), float(row['Z_mm'])
            b = float(row['Breite_mm'])
            y0 = width - y0_raw - b
            y1, z1 = y0 + b, z0 + float(row['Höhe_mm'])
            fig.add_shape(type='rect', x0=y0, y0=z0, x1=y1, y1=z1, line=dict(width=1), fillcolor='rgba(100,100,100,0.28)')
            fig.add_annotation(x=(y0 + y1) / 2, y=(z0 + z1) / 2, text=_view_label(row), showarrow=False, font=dict(size=10))
        fig.update_xaxes(range=[0, max(width, 1)], constrain='domain')
        fig.update_yaxes(range=[0, max(max_height, 1)])

    if loaded.empty:
        fig.add_annotation(
            text='Auf dieser Pritsche sind keine Einheiten platziert',
            x=0.5,
            y=0.5,
            xref='paper',
            yref='paper',
            showarrow=False,
            font=dict(size=14),
        )

    fig.update_layout(height=450, showlegend=False, margin=dict(l=20, r=20, t=50, b=20))
    return fig


def clean_placements_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Konvertiert manuell bearbeitete Platzierungswerte wieder in saubere Zahlen."""
    result = df.copy()
    numeric_cols = ['Fuhre_Nr', 'Anzahl_Bauteile', 'X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Drehung', 'Gewicht_kg', 'Einlage_unten_mm', 'Einlage_oben_mm', 'Z_manuell_mm', 'Manuelle_Reihenfolge']
    for col in numeric_cols:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce')
    if 'Pritsche' in result.columns:
        result['Pritsche'] = result['Pritsche'].fillna('').astype(str)
    if 'Einheit_ID' in result.columns:
        result['Einheit_ID'] = result['Einheit_ID'].fillna('').astype(str)
    return result


def _rect_overlap_area(ax: float, ay: float, aw: float, ah: float, bx: float, by: float, bw: float, bh: float) -> float:
    """Überlappungsfläche zweier Rechtecke in der Pritschen-Draufsicht."""
    x0 = max(ax, bx)
    y0 = max(ay, by)
    x1 = min(ax + aw, bx + bw)
    y1 = min(ay + ah, by + bh)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    return float((x1 - x0) * (y1 - y0))


def _platform_row_for_name(platforms_df: pd.DataFrame, pname: str) -> Optional[pd.Series]:
    if platforms_df is None or platforms_df.empty:
        return None
    match = platforms_df[platforms_df['Pritsche'].astype(str) == str(pname)]
    if match.empty:
        return None
    return match.iloc[0]


def calculate_underbau_rows_for_platform(
    placements_df: pd.DataFrame,
    platform: pd.Series,
    min_support_ratio: float = 0.65,
    min_underbau_height: float = 20.0,
    tolerance: float = 1.0,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Ermittelt notwendigen Unterbau / Aufdopplung für eine Pritsche.

    Die Logik ist bewusst als Verlade-Hinweis aufgebaut:
    - Wenn über einer darunterliegenden Lage eine grössere freie Höhe entsteht,
      wird ein Unterbau-Eintrag erzeugt.
    - Wenn die Auflagefläche zu klein ist, wird zusätzlich eine Warnung erzeugt.
    - Es wird keine neue Verladung gerechnet und die Bauteile werden nicht verschoben.
    """
    columns = list(placements_df.columns) if placements_df is not None and not placements_df.empty else []
    warning_cols = ['Typ', 'Pritsche', 'Einheit_ID', 'Warnung', 'Details']
    if placements_df is None or placements_df.empty or platform is None:
        return pd.DataFrame(columns=columns), pd.DataFrame(columns=warning_cols)

    pname = str(platform.get('Pritsche', ''))
    rows = placements_df[placements_df['Pritsche'].astype(str) == pname].copy()
    rows = rows[rows['X_mm'].notna() & rows['Y_mm'].notna() & rows['Z_mm'].notna()].copy()
    if rows.empty:
        return pd.DataFrame(columns=columns), pd.DataFrame(columns=warning_cols)

    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    real_rows = rows[~rows.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)].copy()
    planned_support_rows = rows[rows.get('Typ', pd.Series(dtype=str)).astype(str).eq('Unterbau')].copy()
    if real_rows.empty:
        return pd.DataFrame(columns=columns), pd.DataFrame(columns=warning_cols)

    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm']:
        rows[col] = pd.to_numeric(rows[col], errors='coerce').fillna(0.0)

    base_height = safe_number(platform.get('Kantholz_erste_Lage_mm'), 0.0)
    bundle_spacer = safe_number(platform.get('Einlage_zwischen_Lagen_mm'), 0.0)
    general_spacer = safe_number(platform.get('Einlage_allgemein_mm'), 0.0)
    min_support_ratio = max(0.0, min(1.0, float(min_support_ratio)))
    min_underbau_height = max(0.0, float(min_underbau_height))

    underbau_rows: List[Dict[str, Any]] = []
    warnings: List[Dict[str, Any]] = []
    existing_keys = set()

    # Nur Bauteile/Bunde oberhalb der ersten Ebene prüfen.
    support_rows = pd.concat([real_rows, planned_support_rows], ignore_index=True, sort=False)
    check_rows = real_rows[real_rows['Z_mm'] > base_height + tolerance].copy()
    for _, row in check_rows.sort_values(['Z_mm', 'X_mm', 'Y_mm'], kind='stable').iterrows():
        x = safe_number(row.get('X_mm'))
        y = safe_number(row.get('Y_mm'))
        z = safe_number(row.get('Z_mm'))
        lx = safe_number(row.get('Länge_mm'))
        by = safe_number(row.get('Breite_mm'))
        footprint = max(1.0, lx * by)
        row_typ = str(row.get('Typ', '') or '').strip()
        expected_spacer = bundle_spacer if row_typ == 'Bund' else general_spacer

        # Direkter Kontakt endet genau bei Z des oberen Elements und muss als
        # tragende Auflage zählen. Die frühere Grenze ``z - tolerance`` schloss
        # diese echten Kontaktflächen aus und erzeugte falsche Unterbauwarnungen.
        below = support_rows[(support_rows['Z_mm'] + support_rows['Höhe_mm']) <= z + tolerance].copy()
        overlap_area = 0.0
        closest_top = base_height
        overlap_rows = []
        for _, b in below.iterrows():
            ov = _rect_overlap_area(x, y, lx, by, safe_number(b.get('X_mm')), safe_number(b.get('Y_mm')), safe_number(b.get('Länge_mm')), safe_number(b.get('Breite_mm')))
            if ov <= 0:
                continue
            overlap_area += ov
            top_b = safe_number(b.get('Z_mm')) + safe_number(b.get('Höhe_mm'))
            closest_top = max(closest_top, top_b)
            overlap_rows.append((b, ov, top_b))
        support_ratio = min(1.0, overlap_area / footprint)

        # Unterbau nur dann erzwingen, wenn auf der höchsten realen Auflageebene
        # nicht genug tragende Fläche vorhanden ist. Das vermeidet falschen Unterbau
        # bei Teilen/Bunden, die über die Y-Mitte spannen oder links/rechts real aufliegen.
        top_overlap_area = sum(ov for _b, ov, top_b in overlap_rows if abs(top_b - closest_top) <= tolerance + 1e-6)
        top_support_ratio = min(1.0, top_overlap_area / footprint) if footprint > 0 else 0.0

        free_gap = max(0.0, z - closest_top - max(0.0, expected_spacer))
        einheit_id = str(row.get('Einheit_ID', ''))
        if support_ratio + 1e-6 < min_support_ratio:
            warnings.append({
                'Typ': 'Auflage',
                'Pritsche': pname,
                'Einheit_ID': einheit_id,
                'Warnung': 'Auflagefläche prüfen',
                'Details': f'Auflage ca. {support_ratio*100:.0f}% < {min_support_ratio*100:.0f}% bei Z={z:.0f} mm',
            })

        if free_gap >= min_underbau_height and top_support_ratio + 1e-6 < min_support_ratio:
            ub_h = round(free_gap, 1)
            ub_z = round(z - ub_h, 1)
            key = (round(x, 1), round(y, 1), round(ub_z, 1), round(lx, 1), round(by, 1), round(ub_h, 1))
            if key not in existing_keys:
                existing_keys.add(key)
                base = {col: '' for col in columns}
                for col in columns:
                    try:
                        base[col] = row.get(col, '')
                    except Exception:
                        pass
                label = _fmt_bsd_mm_label('Unterbau', ub_h)
                base.update({
                    'Typ': 'Unterbau',
                    'Einheit_ID': f'UB_{einheit_id}' if einheit_id else 'UB',
                    'Bauteile': label,
                    'Bauteile_Liste': label,
                    'Ansicht_Label': label,
                    'Ansicht_Liste': label,
                    'Anzahl_Bauteile': 0,
                    'X_mm': x,
                    'Y_mm': y,
                    'Z_mm': ub_z,
                    'Länge_mm': lx,
                    'Breite_mm': by,
                    'Höhe_mm': ub_h,
                    'Gewicht_kg': 0.0,
                    'Ebene': 'Unterbau automatisch',
                })
                underbau_rows.append(base)
                warnings.append({
                    'Typ': 'Unterbau',
                    'Pritsche': pname,
                    'Einheit_ID': einheit_id,
                    'Warnung': 'Unterbau erforderlich',
                    'Details': f'{ub_h:.0f} mm unter {einheit_id} / Z={z:.0f} mm',
                })

    return pd.DataFrame(underbau_rows, columns=columns), pd.DataFrame(warnings, columns=warning_cols)


def add_underbau_rows_to_placements(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    min_support_ratio: float = 0.65,
    min_underbau_height: float = 20.0,
    enabled: bool = True,
    draw_underbau_rows: bool = True,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Prüft Auflage/Unterbau und fügt Hilfszeilen nur bei Wunsch ein.

    V112: Die Prüfung/Warnung kann aktiv sein, ohne dass Unterbau/Auflager in
    PDF, BSD oder Ansichten eingezeichnet werden.
    """
    if not enabled or placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return placements_df.copy() if placements_df is not None else pd.DataFrame(), pd.DataFrame(columns=['Typ', 'Pritsche', 'Einheit_ID', 'Warnung', 'Details'])
    helpers: List[pd.DataFrame] = []
    warnings: List[pd.DataFrame] = []
    for _, platform in platforms_df.iterrows():
        platform_min_ratio = max(
            0.0,
            min(
                1.0,
                safe_number(platform.get('Mindest_Stützbreite_%'), float(min_support_ratio) * 100.0) / 100.0,
            ),
        )
        h, w = calculate_underbau_rows_for_platform(
            placements_df,
            platform,
            min_support_ratio=platform_min_ratio,
            min_underbau_height=min_underbau_height,
        )
        if h is not None and not h.empty:
            helpers.append(h)
        if w is not None and not w.empty:
            warnings.append(w)
    result = placements_df.copy()
    if helpers and bool(draw_underbau_rows):
        result = pd.concat([result] + helpers, ignore_index=True, sort=False)
    warn_df = pd.concat(warnings, ignore_index=True, sort=False) if warnings else pd.DataFrame(columns=['Typ', 'Pritsche', 'Einheit_ID', 'Warnung', 'Details'])
    return result, warn_df

def compute_loading_warnings(placements_df: pd.DataFrame, platforms_df: pd.DataFrame) -> pd.DataFrame:
    """Prüft Länge, Breite, Höhe, Gewicht, negative Positionen und nicht verladen."""
    warnings: List[Dict[str, Any]] = []
    if placements_df is None or placements_df.empty:
        return pd.DataFrame([{'Typ': 'Info', 'Pritsche': '', 'Einheit_ID': '', 'Warnung': 'Keine Platzierung vorhanden', 'Details': ''}])

    platform_lookup: Dict[str, Dict[str, float]] = {}
    if platforms_df is not None and not platforms_df.empty:
        for _, row in platforms_df.iterrows():
            name = str(row.get('Pritsche', ''))
            platform_lookup[name] = {
                'eff_length': safe_number(row.get('Länge_mm')) + safe_number(row.get('Überhang_vorne_mm')) + safe_number(row.get('Überhang_hinten_mm')),
                'width': safe_number(row.get('Breite_mm')),
                'max_height': safe_number(row.get('Max_Höhe_mm')),
                'max_weight': safe_number(row.get('Max_Gewicht_kg')),
                'own_weight': safe_number(row.get('Eigengewicht_Pritsche_kg')),
                'base_height': safe_number(row.get('Kantholz_erste_Lage_mm')),
            }

    for _, row in placements_df.iterrows():
        pritsche = str(row.get('Pritsche', ''))
        einheit = str(row.get('Einheit_ID', ''))

        if pritsche == 'NICHT VERLADEN':
            warnings.append({'Typ': 'Nicht verladen', 'Pritsche': pritsche, 'Einheit_ID': einheit, 'Warnung': 'Einheit wurde nicht platziert', 'Details': str(row.get('Ebene', ''))})
            continue

        if pritsche not in platform_lookup:
            warnings.append({'Typ': 'Pritsche', 'Pritsche': pritsche, 'Einheit_ID': einheit, 'Warnung': 'Pritsche nicht in Stammdaten gefunden', 'Details': 'Name der Pritsche prüfen'})
            continue

        limits = platform_lookup[pritsche]
        x = safe_number(row.get('X_mm'), 0.0)
        y = safe_number(row.get('Y_mm'), 0.0)
        z = safe_number(row.get('Z_mm'), 0.0)
        length = safe_number(row.get('Länge_mm'), 0.0)
        width = safe_number(row.get('Breite_mm'), 0.0)
        height = safe_number(row.get('Höhe_mm'), 0.0)

        if x < 0 or y < 0 or z < 0:
            warnings.append({'Typ': 'Position', 'Pritsche': pritsche, 'Einheit_ID': einheit, 'Warnung': 'Negative Position', 'Details': f'X={x:.0f}, Y={y:.0f}, Z={z:.0f}'})
        if x + length > limits['eff_length']:
            warnings.append({'Typ': 'Länge', 'Pritsche': pritsche, 'Einheit_ID': einheit, 'Warnung': 'Länge / Überhang überschritten', 'Details': f'{x + length:.0f} mm > {limits["eff_length"]:.0f} mm'})
        if y + width > limits['width']:
            warnings.append({'Typ': 'Breite', 'Pritsche': pritsche, 'Einheit_ID': einheit, 'Warnung': 'Breite überschritten', 'Details': f'{y + width:.0f} mm > {limits["width"]:.0f} mm'})
        check_height = z + height if z >= limits.get('base_height', 0.0) - 0.1 else z + height + limits.get('base_height', 0.0)
        if check_height > limits['max_height']:
            warnings.append({'Typ': 'Höhe', 'Pritsche': pritsche, 'Einheit_ID': einheit, 'Warnung': 'Höhe überschritten', 'Details': f'{check_height:.0f} mm > {limits["max_height"]:.0f} mm'})

    if platforms_df is not None and not platforms_df.empty:
        for platform_name, group in placements_df[placements_df['Pritsche'] != 'NICHT VERLADEN'].groupby('Pritsche'):
            name = str(platform_name)
            if name not in platform_lookup:
                continue
            load_weight = pd.to_numeric(group.get('Gewicht_kg'), errors='coerce').fillna(0).sum()
            own_weight = platform_lookup[name].get('own_weight', 0.0)
            total_weight = load_weight + own_weight
            max_weight = platform_lookup[name]['max_weight']
            if total_weight > max_weight:
                warnings.append({'Typ': 'Gewicht', 'Pritsche': name, 'Einheit_ID': '', 'Warnung': 'Max. Gesamtgewicht überschritten', 'Details': f'{total_weight:.0f} kg inkl. Eigengewicht > {max_weight:.0f} kg'})

            platform_row = next(
                (row for _, row in platforms_df.iterrows() if str(row.get('Pritsche', '')) == name),
                None,
            )
            if platform_row is not None:
                cog = _load_center_of_gravity_values_for_platform(placements_df, platform_row)
                base_length = safe_number(platform_row.get('Länge_mm'), 0.0)
                platform_width = safe_number(platform_row.get('Breite_mm'), 0.0)
                delta_x_signed = safe_number(cog.get('Schwerpunkt_Abstand_X_mm'), 0.0)
                delta_y_signed = safe_number(cog.get('Schwerpunkt_Abstand_Y_mm'), 0.0)
                delta_x = abs(delta_x_signed)
                delta_y = abs(delta_y_signed)
                # Ohne Achslastdaten ist die physische Pritschenmitte die
                # konservative Referenz. 10 % ist eine Warnschwelle, keine
                # automatische Ablehnung.
                limit_x = max(250.0, base_length * 0.10)
                limit_y = max(100.0, platform_width * 0.10)
                if delta_x > limit_x:
                    direction = 'vorne' if delta_x_signed < 0 else 'hinten'
                    warnings.append({
                        'Typ': 'Schwerpunkt längs',
                        'Pritsche': name,
                        'Einheit_ID': '',
                        'Warnung': 'Ladungsschwerpunkt deutlich ausserhalb der Pritschenmitte',
                        'Details': f'{delta_x:.0f} mm {direction}; Warnschwelle {limit_x:.0f} mm. Ladung weiter ausrichten oder Achslast prüfen.',
                    })
                if delta_y > limit_y:
                    direction = 'links' if delta_y_signed < 0 else 'rechts'
                    warnings.append({
                        'Typ': 'Schwerpunkt quer',
                        'Pritsche': name,
                        'Einheit_ID': '',
                        'Warnung': 'Ladungsschwerpunkt deutlich ausserhalb der Pritschenmitte',
                        'Details': f'{delta_y:.0f} mm nach {direction}; Warnschwelle {limit_y:.0f} mm. Queraufteilung prüfen.',
                    })

    # V119: nach allen Ausrichtungen echte Geometrie-/Breitenkollisionen melden.
    collision_df = find_geometry_conflicts(placements_df, platforms_df)
    if collision_df is not None and not collision_df.empty:
        warnings.extend(collision_df.to_dict('records'))

    # Existing warning logic remains unchanged. Check the actual centered
    # bottom member of mixed bundles, not only the bundle envelope.
    centered_issues = centered_bundle_contact_issues(
        placements_df, platforms_df, _rect_union_area, include_internal=True
    )
    warnings.extend(centered_issues.to_dict('records'))
    return pd.DataFrame(warnings)


def recompute_summary_from_placements(placements_df: pd.DataFrame, platforms_df: pd.DataFrame) -> pd.DataFrame:
    """Erstellt die Pritschen-Zusammenfassung neu, damit manuelle Änderungen berücksichtigt werden."""
    rows: List[Dict[str, Any]] = []
    if platforms_df is None or platforms_df.empty:
        return pd.DataFrame()

    for _, prow in platforms_df.iterrows():
        pname = str(prow.get('Pritsche', ''))
        group = placements_df[placements_df.get('Pritsche', pd.Series(dtype=str)).astype(str) == pname] if not placements_df.empty else pd.DataFrame()
        group = group[group.get('X_mm', pd.Series(dtype=float)).notna()] if not group.empty else group
        used_length = float((group['X_mm'] + group['Länge_mm']).max()) if not group.empty else 0.0
        used_width = float((group['Y_mm'] + group['Breite_mm']).max()) if not group.empty else 0.0
        base_height = safe_number(prow.get('Kantholz_erste_Lage_mm'), 0.0)
        if not group.empty:
            raw_height = float((group['Z_mm'] + group['Höhe_mm']).max())
            min_z = float(group['Z_mm'].min())
            # Normal startet die Platzierung bereits auf dem Kantholz. Falls manuell ab Z=0 gesetzt wird,
            # wird das Kantholz trotzdem zur Frachthöhe addiert.
            used_height = raw_height if min_z >= base_height - 0.1 else raw_height + base_height
        else:
            used_height = base_height
        used_weight = float(pd.to_numeric(group.get('Gewicht_kg'), errors='coerce').fillna(0).sum()) if not group.empty else 0.0
        platform_own_weight = safe_number(prow.get('Eigengewicht_Pritsche_kg'), 0.0)
        cog_vals = _load_center_of_gravity_values_for_platform(placements_df, prow)
        rows.append({
            'Fuhre_Nr': prow.get('Fuhre_Nr'),
            'Fuhrenoption': prow.get('Fuhrenoption'),
            'Pritschenname': prow.get('Pritschenname'),
            'Pritsche': pname,
            'Länge genutzt_mm': round(used_length, 1),
            'Breite genutzt_mm': round(used_width, 1),
            'Höhe genutzt_mm': round(used_height, 1),
            'Gewicht genutzt_kg': round(used_weight, 2),
            'Eigengewicht Pritsche_kg': round(platform_own_weight, 2),
            'Gesamtgewicht inkl. Pritsche_kg': round(used_weight + platform_own_weight, 2),
            'Max Länge effektiv_mm': round(safe_number(prow.get('Länge_mm')) + safe_number(prow.get('Überhang_vorne_mm')) + safe_number(prow.get('Überhang_hinten_mm')), 1),
            'Max Breite_mm': round(safe_number(prow.get('Breite_mm')), 1),
            'Max Höhe_mm': round(safe_number(prow.get('Max_Höhe_mm')), 1),
            'Max Gewicht_kg': round(safe_number(prow.get('Max_Gewicht_kg')), 1),
            'Schwerpunkt_X_mm': round(cog_vals.get('Schwerpunkt_X_mm', 0.0), 1),
            'Schwerpunkt_Y_mm': round(cog_vals.get('Schwerpunkt_Y_mm', 0.0), 1),
            'Pritschenmitte_X_mm': round(cog_vals.get('Pritschenmitte_X_mm', 0.0), 1),
            'Schwerpunkt_Abstand_X_mm': round(cog_vals.get('Schwerpunkt_Abstand_X_mm', 0.0), 1),
            'Schwerpunkt_X_ab_Vorne_mm': round(cog_vals.get('Schwerpunkt_X_ab_Vorne_mm', 0.0), 1),
            'Pritschenmitte_ab_Vorne_mm': round(cog_vals.get('Pritschenmitte_ab_Vorne_mm', 0.0), 1),
            'Schwerpunkt_Abstand_ab_Vorne_mm': round(cog_vals.get('Schwerpunkt_Abstand_ab_Vorne_mm', 0.0), 1),
        })
    return pd.DataFrame(rows)


def _format_bsd_cell(row: pd.Series) -> str:
    """Beschriftung für die Ladeplan-BSD-Matrix."""
    bauteile = str(row.get('Bauteile', '') or '').strip()
    einheit = str(row.get('Einheit_ID', '') or '').strip()
    typ = str(row.get('Typ', '') or '').strip()
    anzahl = int(safe_number(row.get('Anzahl_Bauteile'), 1))

    if bauteile and bauteile.lower() != 'nan':
        label = bauteile
    else:
        label = einheit

    if typ == 'Bund' and einheit:
        return f'{einheit} ({anzahl} Stk.)\n{label}'
    return label or einheit


def _orientation_flags_from_meta(project_meta: Optional[Dict[str, Any]] = None) -> Tuple[bool, bool]:
    """Fixe Orientierung für Ladeplan/PDF.

    V84:
    Die Orientierung ist nicht mehr über die Oberfläche verstellbar, damit die
    Darstellung nicht optisch "schön", aber fachlich falsch gedreht werden kann.

    Fix:
    - Vorne = X=max
    - Hinten = X=0
    - Links = Y=0
    - Rechts = Y=max
    """
    return True, False


def _position_slot_for_bsd(
    row: pd.Series,
    eff_length: float,
    platform_width: float,
    front_at_x_max: bool = False,
    left_at_y_max: bool = False,
) -> str:
    """Ordnet eine Einheit einer BSD-Position zu.

    V84:
    Die BSD-Tabelle verwendet dieselbe einfache Positionslogik wie die
    Visualisierung: Entscheidend ist der Mittelpunkt des sichtbaren Rechtecks.

    - X-Mitte bestimmt vorne/hinten.
    - Y-Mitte bestimmt links/rechts.
    - Exakt X-mittig bleibt gemäss BSD-Regel "vorne".
    - Ein Bund, der die X-Mitte nur berührt/überspannt, wird NICHT automatisch
      nach vorne gezwungen, wenn sein Mittelpunkt hinten liegt.
    """
    x0 = safe_number(row.get('X_mm'))
    y0 = safe_number(row.get('Y_mm'))
    length = safe_number(row.get('Länge_mm'))
    width = safe_number(row.get('Breite_mm'))
    x_mid = x0 + length / 2.0
    y_mid = y0 + width / 2.0

    x_center = eff_length / 2.0 if eff_length else 0.0
    y_center = platform_width / 2.0 if platform_width else 0.0

    # Nur wirklich mittig als "vorne" behandeln. Keine grosse Toleranz,
    # weil sonst hinten liegende Bauteile fälschlich in "vorne" landen.
    center_tolerance = 50.0
    x_is_middle = abs(x_mid - x_center) <= center_tolerance

    if x_is_middle:
        front_back = 'Vorne'
    elif front_at_x_max:
        front_back = 'Vorne' if x_mid >= x_center else 'Hinten'
    else:
        front_back = 'Vorne' if x_mid <= x_center else 'Hinten'

    if left_at_y_max:
        left_right = 'links' if y_mid >= y_center else 'rechts'
    else:
        left_right = 'links' if y_mid <= y_center else 'rechts'

    return f'{front_back} {left_right}'

def _position_slots_for_bsd(
    row: pd.Series,
    eff_length: float,
    platform_width: float,
    front_at_x_max: bool = False,
    left_at_y_max: bool = False,
) -> List[str]:
    """Wie _position_slot_for_bsd, aber breite mittige Elemente können beide Seiten belegen.

    - X mittig bleibt fachlich 'Vorne'.
    - Y wird über die Bauteil-/Bundmitte entschieden.
    - Elemente/Bunde, die nahezu die ganze Pritschenbreite belegen, werden in
      links UND rechts angezeigt. Für die Auflage- und BSD-Logik gelten sie als
      über beide Seiten belegt.
    """
    slot = _position_slot_for_bsd(row, eff_length, platform_width, front_at_x_max, left_at_y_max)
    width = safe_number(row.get('Breite_mm'))
    y0 = safe_number(row.get('Y_mm'))
    y1 = y0 + width
    y_center = platform_width / 2.0 if platform_width else 0.0
    spans_full_width = platform_width > 0 and width >= platform_width * 0.75 and y0 < y_center < y1
    if not spans_full_width:
        return [slot]
    # Breiter/mittiger Bund belegt links und rechts.
    # Vorne/hinten bleibt trotzdem aus der Mittelpunkt-Logik der Visualisierung.
    x0 = safe_number(row.get('X_mm'))
    length = safe_number(row.get('Länge_mm'))
    x_mid = x0 + length / 2.0
    x_center = eff_length / 2.0 if eff_length else 0.0
    x_is_middle = abs(x_mid - x_center) <= 50.0
    fb = 'Vorne' if x_is_middle or slot.startswith('Vorne') else 'Hinten'
    return [f'{fb} links', f'{fb} rechts']


def _load_dimension_rows_for_platform(placements_df: pd.DataFrame, platform: pd.Series) -> pd.DataFrame:
    """Echte Ladungszeilen je Pritsche für Kopfwerte/Bemassung, ohne Kantholz/Einlagen."""
    if placements_df is None or placements_df.empty:
        return pd.DataFrame()
    pname = str(platform.get('Pritsche', ''))
    rows = placements_df[placements_df.get('Pritsche', '').astype(str) == pname].copy()
    if rows.empty:
        return rows
    typ_series = rows.get('Typ', pd.Series(dtype=str)).astype(str)
    skip = ['Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz', 'Unterbau']
    rows = rows[~typ_series.isin(skip)].copy()
    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg']:
        if col in rows.columns:
            rows[col] = pd.to_numeric(rows[col], errors='coerce').fillna(0.0)
    return rows


def _load_dimension_values_for_platform(placements_df: pd.DataFrame, platform: pd.Series, summary_row: Optional[pd.Series] = None) -> Dict[str, float]:
    """Ladungswerte: tatsächliche Abmessung und Gewicht der Ladung."""
    rows = _load_dimension_rows_for_platform(placements_df, platform)
    if rows is not None and not rows.empty:
        length = max(safe_number((rows['X_mm'] + rows['Länge_mm']).max()) - safe_number(rows['X_mm'].min()), 0.0)
        width = max(safe_number((rows['Y_mm'] + rows['Breite_mm']).max()) - safe_number(rows['Y_mm'].min()), 0.0)
        height = max(safe_number((rows['Z_mm'] + rows['Höhe_mm']).max()), 0.0)
        weight = safe_number(rows['Gewicht_kg'].sum(), 0.0)
    else:
        summary_row = summary_row if summary_row is not None else pd.Series(dtype=object)
        length = safe_number(summary_row.get('Länge genutzt_mm'))
        width = safe_number(summary_row.get('Breite genutzt_mm'))
        height = safe_number(summary_row.get('Höhe genutzt_mm'))
        weight = safe_number(summary_row.get('Gewicht genutzt_kg'))
    eigen = safe_number(platform.get('Eigengewicht_Pritsche_kg'), 0.0)
    cog_vals = _load_center_of_gravity_values_for_platform(placements_df, platform)
    return {
        'Länge_Ladung_mm': length,
        'Breite_Ladung_mm': width,
        'Höhe_Ladung_mm': height,
        'Ladegewicht_kg': weight,
        'Eigengewicht_kg': eigen,
        'Gesamtgewicht_kg': weight + eigen,
        'Schwerpunkt_X_mm': cog_vals.get('Schwerpunkt_X_mm', 0.0),
        'Schwerpunkt_Y_mm': cog_vals.get('Schwerpunkt_Y_mm', 0.0),
        'Pritschenmitte_X_mm': cog_vals.get('Pritschenmitte_X_mm', 0.0),
        'Schwerpunkt_Abstand_X_mm': cog_vals.get('Schwerpunkt_Abstand_X_mm', 0.0),
        'Schwerpunkt_X_ab_Vorne_mm': cog_vals.get('Schwerpunkt_X_ab_Vorne_mm', 0.0),
        'Pritschenmitte_ab_Vorne_mm': cog_vals.get('Pritschenmitte_ab_Vorne_mm', 0.0),
        'Schwerpunkt_Abstand_ab_Vorne_mm': cog_vals.get('Schwerpunkt_Abstand_ab_Vorne_mm', 0.0),
    }


def _format_sp_deviation_from_front(value: Any) -> str:
    """Text für Schwerpunktabweichung mit eindeutigem Bezug von vorne.

    Positiv bedeutet: Schwerpunkt liegt weiter hinten als die Pritschenmitte.
    Negativ bedeutet: Schwerpunkt liegt weiter vorne als die Pritschenmitte.
    """
    v = safe_number(value, 0.0)
    if abs(v) < 0.5:
        return 'SP Abw.: 0 mm'
    direction = 'nach hinten' if v > 0 else 'nach vorne'
    return f'SP Abw.: {abs(v):.0f} mm {direction}'

def create_bsd_header_for_platform(
    platform: pd.Series,
    summary_df: pd.DataFrame,
    warnings_df: Optional[pd.DataFrame] = None,
    project_meta: Optional[Dict[str, Any]] = None,
    placements_df: Optional[pd.DataFrame] = None,
) -> Dict[str, Any]:
    """Kopfdaten je Pritsche ähnlich Ladeplan BSD."""
    pname = str(platform.get('Pritsche', ''))
    srow = summary_df[summary_df['Pritsche'].astype(str) == pname] if summary_df is not None and not summary_df.empty else pd.DataFrame()
    srow = srow.iloc[0] if not srow.empty else pd.Series(dtype=object)
    warn_count = 0
    if warnings_df is not None and not warnings_df.empty and 'Pritsche' in warnings_df.columns:
        warn_count = int((warnings_df['Pritsche'].astype(str) == pname).sum())

    project_meta = project_meta or {}
    load_vals = _load_dimension_values_for_platform(placements_df, platform, srow)

    return {
        'Pritsche': pname,
        'Fuhre_Nr': platform.get('Fuhre_Nr', ''),
        'Fuhrenoption': platform.get('Fuhrenoption', ''),
        'Pritschenname': platform.get('Pritschenname', ''),
        'Pritschenhöhe_mm': 0.0,
        'Pritschenbreite_mm': safe_number(platform.get('Breite_mm')),
        'Pritschenlänge_effektiv_mm': safe_number(platform.get('Länge_mm')),
        'Frachthöhe_mm': load_vals['Höhe_Ladung_mm'],
        'Höhe_gesamt_mm': load_vals['Höhe_Ladung_mm'],
        'Länge_gesamt_mm': max(safe_number(platform.get('Länge_mm')), load_vals['Länge_Ladung_mm']),
        'Breite_gesamt_mm': load_vals['Breite_Ladung_mm'],
        'Ladegewicht_kg': load_vals['Ladegewicht_kg'],
        'Eigengewicht_Pritsche_kg': load_vals['Eigengewicht_kg'],
        'Gesamtgewicht_kg': load_vals['Gesamtgewicht_kg'],
        'Schwerpunkt_X_mm': load_vals.get('Schwerpunkt_X_mm', 0.0),
        'Schwerpunkt_Abstand_X_mm': load_vals.get('Schwerpunkt_Abstand_X_mm', 0.0),
        'Pritschenmitte_X_mm': load_vals.get('Pritschenmitte_X_mm', 0.0),
        'Schwerpunkt_X_ab_Vorne_mm': load_vals.get('Schwerpunkt_X_ab_Vorne_mm', 0.0),
        'Pritschenmitte_ab_Vorne_mm': load_vals.get('Pritschenmitte_ab_Vorne_mm', 0.0),
        'Schwerpunkt_Abstand_ab_Vorne_mm': load_vals.get('Schwerpunkt_Abstand_ab_Vorne_mm', 0.0),
        'Max_Gewicht_kg': safe_number(platform.get('Max_Gewicht_kg')),
        'Warnungen': warn_count,
        'Objekt_Name': project_meta.get('Objekt_Name', ''),
        'Transport_Name': project_meta.get('Transport_Name', ''),
        'Sachbearbeiter': project_meta.get('Sachbearbeiter', ''),
        'Datum': project_meta.get('Datum', _now_europe_zurich().strftime('%d.%m.%Y')),
        'Decke': project_meta.get('Decke', ''),
        'Bauabschnitt': project_meta.get('Bauabschnitt', ''),
        'Decke_Attribut': project_meta.get('Decke_Attribut', ''),
        'Bauabschnitt_Attribut': project_meta.get('Bauabschnitt_Attribut', ''),
    }


def _split_bsd_text_list(value: Any, fallback: str = '') -> List[str]:
    """Zerlegt Bauteillisten aus Verladeeinheiten robust."""
    text = str(value or '').strip()
    if not text or text.lower() == 'nan':
        text = str(fallback or '').strip()
    if not text:
        return []
    if '|' in text:
        items = [item.strip() for item in text.split('|')]
    else:
        items = [item.strip() for item in re.split(r'\s*,\s*', text)]
    return [item for item in items if item and item.lower() != 'nan']


def _split_bsd_number_list(value: Any, count: int, fallback_total: float, spacer_height: float) -> List[float]:
    """Zerlegt Einzelhöhen/Längen/Breiten. Fehlen Werte, wird sinnvoll aufgefüllt."""
    text = str(value or '').strip()
    values: List[float] = []
    if text and text.lower() != 'nan':
        raw_items = text.split('|') if '|' in text else re.split(r'[;,]', text)
        for item in raw_items:
            if str(item).strip():
                values.append(safe_number(item, 0.0))
    if count <= 0:
        return values
    if len(values) < count:
        # Wenn keine Einzelhöhen bekannt sind, wird aus der Gesamthöhe abzüglich Einlagen verteilt.
        if not values:
            remaining = max(0.0, fallback_total - max(0, count - 1) * spacer_height)
            default_each = remaining / count if count else fallback_total
        else:
            default_each = values[-1]
        values.extend([default_each] * (count - len(values)))
    return values[:count]


def _fmt_bsd_mm_label(prefix: str, value: float) -> str:
    v = safe_number(value)
    if abs(v - round(v)) < 0.001:
        text = f'{v:.0f}'
    else:
        text = f'{v:.2f}'.rstrip('0').rstrip('.')
    return f'{prefix} {text}'.strip()


def _bsd_position_cols() -> List[str]:
    """BSD-Spalten: Länge = hinten/mitte/vorne, Breite = links/rechts.

    V107:
    - zurück zur kompakten 6-Spalten-BSD
    - mittige / breite Elemente werden NICHT doppelt links und rechts geführt
    - sie erscheinen einmalig in der linken Spalte der passenden Zone
    - optional mit ↔ markiert
    """
    return [
        'Hinten links', 'Mitte links', 'Vorne links',
        'Hinten rechts', 'Mitte rechts', 'Vorne rechts',
    ]


def create_bsd_matrix_for_platform(
    placements_df: pd.DataFrame,
    platform: pd.Series,
    top_first: bool = True,
    front_at_x_max: bool = False,
    left_at_y_max: bool = False,
    bundle_overview_only: bool = False,
) -> pd.DataFrame:
    """Erstellt eine Ladeplan-BSD-Tabelle je Pritsche.

    V84:
    - 6 Positionsspalten: hinten/mitte/vorne je links/rechts.
    - Keine starre Drittel-Logik: Mitte entsteht nur bei 3 X-Gruppen in derselben Bundreihe/Seite.
    - Die Tabelle ist unten ausgerichtet: unten ist unten, Kantholz bleibt unten.
    - Jede Positionsspalte ist ein eigener Stapel; keine gemeinsamen Linien im PDF.
    - Leere Felder entstehen nur oben, wenn ein Stapel weniger Einträge hat.
    - Rechte Zeilen-Kennzahlen werden nicht mehr als Lagewerte verwendet, weil eine Zeile
      nicht mehr dieselbe Höhe über alle Spalten bedeutet.
    """
    position_cols = _bsd_position_cols()
    columns = [
        'Pritsche', 'Fuhre_Nr', 'Lage', 'Z_mm',
        *position_cols,
        *[f'Bemerkung {col.lower()}' for col in position_cols],
        'Höhe_mm', 'Breite_mm', 'Gesamtlänge_mm', 'Gewicht_kg', 'Anzahl_Einheiten', 'Zeilentyp'
    ]
    if placements_df is None or placements_df.empty:
        return pd.DataFrame(columns=columns)

    pname = str(platform.get('Pritsche', ''))
    eff_length = safe_number(platform.get('Länge_mm')) + safe_number(platform.get('Überhang_vorne_mm')) + safe_number(platform.get('Überhang_hinten_mm'))
    platform_width = safe_number(platform.get('Breite_mm'))
    base_height = safe_number(platform.get('Kantholz_erste_Lage_mm'), 0.0)
    spacer_height = safe_number(platform.get('Einlage_zwischen_Lagen_mm'), 0.0)
    platform_general_spacer = safe_number(platform.get('Einlage_allgemein_mm'), 0.0)

    rows = placements_df[placements_df['Pritsche'].astype(str) == pname].copy()
    rows = rows[rows['X_mm'].notna() & rows['Y_mm'].notna() & rows['Z_mm'].notna()].copy()
    if rows.empty:
        return pd.DataFrame(columns=columns)

    for col in ['X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg']:
        rows[col] = pd.to_numeric(rows[col], errors='coerce').fillna(0.0)

    entries: List[Dict[str, Any]] = []
    slot_has_load = {slot: False for slot in position_cols}

    def _row_x_mid(row: pd.Series) -> Optional[float]:
        length = safe_number(row.get('Länge_mm'))
        x0 = safe_number(row.get('X_mm'))
        if length <= 0:
            return None
        return x0 + length / 2.0

    def _row_y_mid(row: pd.Series) -> Optional[float]:
        width = safe_number(row.get('Breite_mm'))
        y0 = safe_number(row.get('Y_mm'))
        if width <= 0:
            return None
        return y0 + width / 2.0

    def _fallback_front_back_by_x(row: pd.Series) -> str:
        """Fallback ohne Mitte: X-Mitte entscheidet vorne/hinten; X-mittig = vorne."""
        x_mid = _row_x_mid(row)
        if x_mid is None or eff_length <= 0:
            return 'Vorne'
        if front_at_x_max:
            return 'Vorne' if x_mid >= eff_length / 2.0 else 'Hinten'
        return 'Vorne' if x_mid <= eff_length / 2.0 else 'Hinten'

    def _row_is_centered_or_wide(row: pd.Series) -> bool:
        """Erkennt mittige / breite Elemente für einmalige BSD-Ausgabe.

        Diese Elemente würden in der 6-Spalten-BSD doppelt wirken, wenn man
        sie gleichzeitig links und rechts zeigt. Deshalb werden sie nur einmal
        in der linken Spalte der passenden Zone geführt und optional mit ↔ markiert.
        """
        width = safe_number(row.get('Breite_mm'))
        y0 = safe_number(row.get('Y_mm'))
        y1 = y0 + width
        y_mid = _row_y_mid(row)
        y_center = platform_width / 2.0 if platform_width else 0.0
        if y_mid is None or platform_width <= 0:
            return False
        spans_center = y0 < y_center < y1
        nearly_full_width = width >= platform_width * 0.70 and spans_center
        centered_partial = spans_center and width >= platform_width * 0.45 and abs(y_mid - y_center) <= max(60.0, platform_width * 0.04)
        return bool(nearly_full_width or centered_partial)

    def _side_names(row: pd.Series) -> List[str]:
        y_mid = _row_y_mid(row)
        y_center = platform_width / 2.0 if platform_width else 0.0
        if y_mid is None:
            return ['links']

        # V107: Mittige/breite Elemente nur einmal links ausgeben, nicht doppelt.
        if _row_is_centered_or_wide(row):
            return ['links']

        if left_at_y_max:
            return ['links'] if y_mid >= y_center else ['rechts']
        return ['links'] if y_mid <= y_center else ['rechts']

    def _cluster_positions_for_layer(items: List[Tuple[int, float]]) -> Dict[int, str]:
        """Erkennt X-Gruppen je echter Lage/Seite.

        Keine starre Drittel-Logik:
        - 1 Gruppe  -> vorne/hinten nach X-Mitte
        - 2 Gruppen -> hinten + vorne
        - 3+ Gruppen -> hinten + mitte + vorne
        """
        if not items:
            return {}

        # Einträge mit ähnlicher X-Mitte zu Gruppen zusammenfassen.
        # 600 mm ist bewusst nur eine Toleranz für fast gleiche Positionen,
        # nicht eine Drittelung der ganzen Pritsche.
        tol = 600.0
        sorted_items = sorted(items, key=lambda t: t[1])
        clusters: List[List[Tuple[int, float]]] = []
        for item in sorted_items:
            if not clusters or abs(item[1] - sum(x for _, x in clusters[-1]) / max(len(clusters[-1]), 1)) > tol:
                clusters.append([item])
            else:
                clusters[-1].append(item)

        # Wenn durch viele kleine Positionsunterschiede mehr als 3 Gruppen entstehen,
        # die nächsten Gruppen zusammenführen, bis nur noch 3 übrig sind.
        while len(clusters) > 3:
            centers = [sum(x for _, x in c) / len(c) for c in clusters]
            gaps = [centers[i + 1] - centers[i] for i in range(len(centers) - 1)]
            merge_i = min(range(len(gaps)), key=lambda i: gaps[i])
            clusters[merge_i].extend(clusters[merge_i + 1])
            del clusters[merge_i + 1]

        centers = [sum(x for _, x in c) / len(c) for c in clusters]
        order = sorted(range(len(clusters)), key=lambda i: centers[i])
        label_by_cluster: Dict[int, str] = {}

        if len(clusters) == 1:
            # BSD-Regel:
            # Ein einzelner X-Stapel / mittiger Restbund / oberer Restbund wird als VORNE geführt.
            # Nicht nach X-Koordinate auf hinten ziehen.
            for idx in order:
                label_by_cluster[idx] = 'Vorne'
        elif len(clusters) == 2:
            if front_at_x_max:
                label_by_cluster[order[0]] = 'Hinten'
                label_by_cluster[order[1]] = 'Vorne'
            else:
                label_by_cluster[order[0]] = 'Vorne'
                label_by_cluster[order[1]] = 'Hinten'
        else:
            if front_at_x_max:
                label_by_cluster[order[0]] = 'Hinten'
                label_by_cluster[order[1]] = 'Mitte'
                label_by_cluster[order[2]] = 'Vorne'
            else:
                label_by_cluster[order[0]] = 'Vorne'
                label_by_cluster[order[1]] = 'Mitte'
                label_by_cluster[order[2]] = 'Hinten'

        result: Dict[int, str] = {}
        for cluster_idx, cluster in enumerate(clusters):
            lbl = label_by_cluster.get(cluster_idx, 'Vorne')
            for row_idx, _ in cluster:
                result[row_idx] = lbl
        return result

    def _build_x_zone_lookup() -> Dict[Tuple[int, str], str]:
        """Erkennt hinten/mitte/vorne gemäss BSD-Textlogik.

        Wichtig V84:
        Mitte entsteht NICHT aus der globalen Pritschenmitte und auch NICHT aus
        einer globalen Stapelgruppierung über die ganze Seite.

        Mitte entsteht nur in einer konkreten Lage / Bundreihe:
        - pro Seite und Z-Lage werden die vorhandenen X-Gruppen angeschaut
        - 1 X-Gruppe  -> vorne oder hinten
        - 2 X-Gruppen -> hinten + vorne
        - 3 X-Gruppen -> hinten + mitte + vorne

        Dadurch bleibt z. B. ein einzelner oberer Bund vorne/rechts und wird
        nicht fälschlich Mitte rechts, nur weil seine X-Position irgendwo
        zwischen anderen Stapeln liegt.
        """
        lookup: Dict[Tuple[int, str], str] = {}
        groups: Dict[Tuple[float, str], List[Tuple[int, float]]] = {}

        for ridx, r in rows.iterrows():
            typ = str(r.get('Typ', '') or '').strip()
            if typ in ['Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz']:
                continue
            x_mid = _row_x_mid(r)
            if x_mid is None:
                continue
            z_key = round(safe_number(r.get('Z_mm')), 1)
            for side in _side_names(r):
                groups.setdefault((z_key, side), []).append((ridx, x_mid))

        for (_z_key, side), items in groups.items():
            zone_by_row = _cluster_positions_for_layer(items)
            for ridx, zone in zone_by_row.items():
                lookup[(ridx, side)] = zone

        return lookup

    x_zone_lookup = _build_x_zone_lookup()

    def _position_slots_6(row: pd.Series) -> List[str]:
        slots_out: List[str] = []
        for side in _side_names(row):
            zone = x_zone_lookup.get((row.name, side))
            if not zone:
                zone = _fallback_front_back_by_x(row)
            slots_out.append(f'{zone} {side}')
        return slots_out

    def _bsd_bundle_tag(row: pd.Series) -> str:
        raw = str(row.get('Einheit_ID', '') or '').strip()
        if not raw:
            return ''
        m = re.match(r'B0*(\d+)$', raw)
        if m:
            return f"B{m.group(1)}"
        return raw

    def add_entry(
        z: float,
        slot: str,
        label: str,
        kind: str,
        height: float = 0.0,
        length: float = 0.0,
        width: float = 0.0,
        weight: float = 0.0,
        remark: str = '',
    ) -> None:
        if slot not in position_cols:
            return
        label_text = str(label or '').strip()
        if not label_text:
            return
        entries.append({
            'z': round(float(z), 1),
            'slot': slot,
            'label': label_text,
            'kind': str(kind or ''),
            'height': safe_number(height, 0.0),
            'length': safe_number(length, 0.0),
            'width': safe_number(width, 0.0),
            'weight': safe_number(weight, 0.0),
            'remark': str(remark or '').strip(),
        })

    # Bauteile/Bunde als einzelne sichtbare Einträge je 6er-Position zerlegen.
    for _, row in rows.sort_values(['Z_mm', 'X_mm', 'Y_mm'], kind='stable').iterrows():
        typ = str(row.get('Typ', '') or '').strip()
        if typ in ['Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz']:
            continue
        slots_for_row = _position_slots_6(row)
        for slot in slots_for_row:
            slot_has_load[slot] = True

        count = max(1, int(safe_number(row.get('Anzahl_Bauteile'), 1)))
        labels = _split_bsd_text_list(row.get('Ansicht_Liste', ''), row.get('Bauteile_Liste', row.get('Bauteile', row.get('Einheit_ID', ''))))
        if not labels:
            labels = [_format_bsd_cell(row)]

        centered_single_display = _row_is_centered_or_wide(row)

        if typ == 'Unterbau':
            label = labels[0] if labels else _format_bsd_cell(row)
            if centered_single_display and '↔' not in str(label):
                label = f"{label} ↔"
            for slot in slots_for_row:
                add_entry(row['Z_mm'], slot, label, 'Unterbau', row['Höhe_mm'], row['Länge_mm'], row['Breite_mm'], 0.0, 'Ausgleich / Aufdopplung')
            continue

        if typ != 'Bund' or count <= 1:
            label = labels[0] if labels else _format_bsd_cell(row)
            if centered_single_display and '↔' not in str(label):
                label = f"{label} ↔"
            for slot in slots_for_row:
                add_entry(row['Z_mm'], slot, label, 'Bauteil', row['Höhe_mm'], row['Länge_mm'], row['Breite_mm'], row['Gewicht_kg'], '')
            continue

        if bundle_overview_only:
            # Option v85: bei kleinen Stabbauteilen nur den Bund im BSD/Verladeplan zeigen.
            # Die einzelnen Bauteile stehen im Bund-Begleitzettel. Geometrie/Verladung bleibt unverändert.
            label = _bundle_display_tag(row)
            if centered_single_display and '↔' not in str(label):
                label = f"{label} ↔"
            for slot in slots_for_row:
                add_entry(row['Z_mm'], slot, label, 'Bund', row['Höhe_mm'], row['Länge_mm'], row['Breite_mm'], row['Gewicht_kg'], '')
            continue

        # Bund: Nummern bleiben einzeln sichtbar, Bundnummer bleibt erhalten.
        labels = (labels + [labels[-1]] * count)[:count]
        internal_spacer = safe_number(row.get('Einlage_allgemein_mm'), platform_general_spacer)
        if internal_spacer <= 0:
            internal_spacer = 0.0
        part_heights = _split_bsd_number_list(row.get('Einzelhöhen_mm', ''), count, row['Höhe_mm'], internal_spacer)
        part_lengths = _split_bsd_number_list(row.get('Einzellängen_mm', ''), count, row['Länge_mm'], 0.0)
        part_widths = _split_bsd_number_list(row.get('Einzelbreiten_mm', ''), count, row['Breite_mm'], 0.0)

        # Interne Reihenfolge bleibt fachlich wie bisher: Liste oben->unten, Z unten->oben.
        labels_bottom_to_top = list(reversed(labels))
        part_heights_bottom_to_top = list(reversed(part_heights))
        part_lengths_bottom_to_top = list(reversed(part_lengths))
        part_widths_bottom_to_top = list(reversed(part_widths))
        part_weight = safe_number(row.get('Gewicht_kg')) / count if count else safe_number(row.get('Gewicht_kg'))
        z_cursor = safe_number(row.get('Z_mm'))
        bund_tag = _bsd_bundle_tag(row)

        for i, label in enumerate(labels_bottom_to_top):
            ph = safe_number(part_heights_bottom_to_top[i] if i < len(part_heights_bottom_to_top) else row['Höhe_mm'])
            pl = safe_number(part_lengths_bottom_to_top[i] if i < len(part_lengths_bottom_to_top) else row['Länge_mm'])
            pw = safe_number(part_widths_bottom_to_top[i] if i < len(part_widths_bottom_to_top) else row['Breite_mm'])
            visible_label = f"{bund_tag}:{label}" if bund_tag else str(label)
            if centered_single_display and '↔' not in visible_label:
                visible_label = f"{visible_label} ↔"
            for slot in slots_for_row:
                add_entry(z_cursor, slot, visible_label, 'Bund-Bauteil', ph, pl, pw, part_weight, bund_tag)
            z_cursor += ph
            if i < count - 1 and internal_spacer > 0:
                # BSD V84:
                # Einlage innerhalb eines Bundes wird NICHT als eigene sichtbare Zeile ausgegeben,
                # weil sie den Bund optisch trennt. Die Höhe bleibt intern erhalten.
                z_cursor += internal_spacer

    # Kantholz ganz unten je belegter 6er-Spalte.
    if base_height > 0:
        for slot, has_load in slot_has_load.items():
            if has_load:
                add_entry(0.0, slot, _fmt_bsd_mm_label('Kantholz', base_height), 'Kantholz erste Lage', base_height, eff_length, platform_width, 0.0, '')

    # Einlagen zwischen separaten Lagen je 6er-Spalte.
    layer_z_values = sorted({round(float(v), 1) for v in rows['Z_mm'].tolist() if float(v) > base_height + 0.1})
    existing_spacer_keys = {(round(e['z'], 1), e['slot']) for e in entries if 'Einlage' in e['kind'] or 'Lagenholz' in e['kind']}
    existing_real_keys = {(round(e['z'], 1), e['slot']) for e in entries if 'Bauteil' in e['kind'] or e['kind'] == 'Unterbau'}

    for z_val in layer_z_values:
        layer_rows = rows[rows['Z_mm'].round(1) == z_val].copy()
        for _, lrow in layer_rows.iterrows():
            ltyp = str(lrow.get('Typ', '') or '').strip()
            if ltyp in ['Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz']:
                continue
            slots_for_lrow = _position_slots_6(lrow)
            is_bundle_layer = ltyp == 'Bund'
            if is_bundle_layer and spacer_height > 0:
                effective_layer_spacer = spacer_height
                spacer_kind = 'Lagenholz'
            elif platform_general_spacer > 0:
                effective_layer_spacer = platform_general_spacer
                spacer_kind = 'Einlage'
            else:
                continue
            z_spacer = round(max(0.0, z_val - effective_layer_spacer), 1)
            for slot in slots_for_lrow:
                if (z_spacer, slot) not in existing_spacer_keys and (z_spacer, slot) not in existing_real_keys:
                    add_entry(z_spacer, slot, _fmt_bsd_mm_label('Einlage', effective_layer_spacer), spacer_kind, effective_layer_spacer, lrow['Länge_mm'], lrow['Breite_mm'], 0.0, '')

    if not entries:
        return pd.DataFrame(columns=columns)

    # Einlage-/Lagenholz-Zeilen nicht exakt auf Bauteil-Z setzen.
    real_z_levels = {round(e['z'], 1) for e in entries if ('Bauteil' in e['kind']) or e['kind'] == 'Unterbau'}
    for e in entries:
        if (('Einlage' in e['kind']) or ('Lagenholz' in e['kind'])) and round(e['z'], 1) in real_z_levels:
            e['z'] = round(max(0.1, float(e['z']) - 0.2), 1)

    # V84: geometrischer Abgleich für die BSD-Darstellung.
    # Die echte Z-Höhe bestimmt die ungefähre optische Lage.
    # Wichtig: Im PDF werden daraus KEINE gemeinsamen Tabellenlinien gezeichnet.
    # So bleiben aufliegende/obere Bunde optisch oben und werden nicht als eigener Bodenstapel
    # nach unten gezogen.
    z_levels = sorted({round(float(e.get('z', 0.0)), 1) for e in entries})
    display_levels = list(reversed(z_levels)) if top_first else z_levels
    lage_lookup = {z: i + 1 for i, z in enumerate(z_levels)}

    matrix_rows: List[Dict[str, Any]] = []
    for z_key in display_levels:
        level_entries = [e for e in entries if round(float(e.get('z', 0.0)), 1) == z_key]
        out: Dict[str, Any] = {
            'Pritsche': pname,
            'Fuhre_Nr': platform.get('Fuhre_Nr', ''),
            'Lage': lage_lookup.get(z_key, ''),
            'Z_mm': round(float(z_key), 1),
            'Höhe_mm': '',
            'Breite_mm': '',
            'Gesamtlänge_mm': '',
            'Gewicht_kg': '',
            'Anzahl_Einheiten': '',
            'Zeilentyp': 'BSD-6-Spalten-Z-Abgleich',
        }
        for col in position_cols:
            out[col] = ''
            out[f'Bemerkung {col.lower()}'] = ''

        for slot in position_cols:
            slot_entries = [e for e in level_entries if e['slot'] == slot and str(e.get('label', '')).strip()]
            if not slot_entries:
                continue
            slot_entries = sorted(slot_entries, key=lambda e: (str(e.get('kind', '')), _natural_sort_text(e.get('label', ''))))
            if slot_entries and all(str(e.get('kind', '')) == 'Bund' for e in slot_entries):
                out[slot] = ' / '.join(str(e.get('label', '') or '') for e in slot_entries)
            else:
                out[slot] = '\n'.join(str(e.get('label', '') or '') for e in slot_entries)
            remarks = [str(e.get('remark', '') or '').strip() for e in slot_entries if str(e.get('remark', '') or '').strip()]
            if remarks:
                out[f'Bemerkung {slot.lower()}'] = '\n'.join(remarks)

        matrix_rows.append(out)

    return pd.DataFrame(matrix_rows, columns=columns)

def create_all_bsd_matrices(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    warnings_df: Optional[pd.DataFrame] = None,
    project_meta: Optional[Dict[str, Any]] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Erstellt Kopfdaten und Ladeplan-BSD-Matrix für jede verwendete Pritsche."""
    if platforms_df is None or platforms_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    header_rows: List[Dict[str, Any]] = []
    matrix_frames: List[pd.DataFrame] = []
    front_at_x_max, left_at_y_max = _orientation_flags_from_meta(project_meta)
    bundle_overview_only = _project_meta_bool(project_meta, 'Bundnummern_nur_in_Verladung', False)
    for _, platform in platforms_df.iterrows():
        pname = str(platform.get('Pritsche', ''))
        has_load = placements_df is not None and not placements_df.empty and (placements_df['Pritsche'].astype(str) == pname).any()
        if not has_load:
            # Leere Pritschen nicht als Ladeplan ausgeben.
            continue
        header_rows.append(create_bsd_header_for_platform(platform, summary_df, warnings_df, project_meta, placements_df))
        matrix = create_bsd_matrix_for_platform(placements_df, platform, front_at_x_max=front_at_x_max, left_at_y_max=left_at_y_max, bundle_overview_only=bundle_overview_only)
        if not matrix.empty:
            matrix_frames.append(matrix)

    header_df = pd.DataFrame(header_rows)
    matrix_df = pd.concat(matrix_frames, ignore_index=True) if matrix_frames else pd.DataFrame()
    return header_df, matrix_df


def _pdf_projection_values(row: pd.Series, view: str, eff_length: float, width: float, front_at_x_max: bool = False, left_at_y_max: bool = False) -> Tuple[float, float, float, float, float]:
    """Gibt projiziertes Rechteck und Tiefenwert für eine Ansicht zurück."""
    x = safe_number(row.get('X_mm'))
    y = safe_number(row.get('Y_mm'))
    z = safe_number(row.get('Z_mm'))
    lx = safe_number(row.get('Länge_mm'))
    by = safe_number(row.get('Breite_mm'))
    hz = safe_number(row.get('Höhe_mm'))

    if view == 'top':
        return x, y, lx, by, z + hz
    if view == 'top_rotated':
        # 90° gedrehte Draufsicht: horizontal = Fahrzeugbreite, vertikal = Länge / Fahrtrichtung.
        px = (width - y - by) if left_at_y_max else y
        py = x
        return px, py, by, lx, z + hz

    # Linke/rechte Seitenansicht an die gewählte Links-Orientierung koppeln.
    # links = Y klein (Standard) oder links = Y gross.
    side_from_y_min = (view in ('side', 'side_left') and not left_at_y_max) or (view == 'side_right' and left_at_y_max)
    side_from_y_max = (view == 'side_right' and not left_at_y_max) or (view in ('side', 'side_left') and left_at_y_max)
    if side_from_y_min:
        return x, z, lx, hz, -y
    if side_from_y_max:
        # Rechte Seitenansicht in gleicher Längs-Flucht wie links, nur von der Gegenseite betrachtet.
        return x, z, lx, hz, y + by

    # Vorder-/Rückansicht an die gewählte Vorne-Orientierung koppeln.
    # vorne = X klein (Standard) oder vorne = X gross.
    front_from_x_min = (view == 'front' and not front_at_x_max) or (view == 'back' and front_at_x_max)
    if front_from_x_min:
        return width - y - by, z, by, hz, -x

    # Ansicht von X gross.
    return y, z, by, hz, x + lx


def _pdf_visible_sort_value(row: pd.Series, view: str, eff_length: float, width: float, front_at_x_max: bool = False, left_at_y_max: bool = False) -> float:
    """Sortierwert: zuerst verdeckte, zuletzt sichtbare Bauteile zeichnen."""
    return _pdf_projection_values(row, view, eff_length, width, front_at_x_max, left_at_y_max)[4]


def _pdf_label_lines(row: pd.Series, view: str, bundle_overview_only: bool = False) -> List[str]:
    """Beschriftung für PDF-Ansichten.

    Bei Bunden werden die Nummern nicht nebeneinander geschrieben, sondern
    in der Verladereihenfolge untereinander. In der Draufsicht sieht man nur
    die oberste Nummer eines Bundes.
    """
    label = _format_label_value(row.get('Ansicht_Label'))
    if not label:
        label = _format_label_value(row.get('Bauteile'))
    if not label:
        label = _format_label_value(row.get('Einheit_ID'))

    if str(row.get('Typ', '')).strip() == 'Bund':
        if bundle_overview_only:
            return [_bundle_display_tag(row)]
        labels = _split_bsd_text_list(row.get('Ansicht_Liste', ''), row.get('Bauteile_Liste', label))
        labels = [str(v).strip() for v in labels if str(v).strip()]
        if labels:
            if view == 'top':
                # Draufsicht: sichtbar ist die oberste Lage im Bund.
                # Die Liste im Bund ist logisch von oben nach unten.
                return [labels[0]]
            # Die PDF-Funktion zeichnet mehrere Zeilen von unten nach oben.
            # Damit die erste Nummer der Bundliste wirklich oben steht, wird nur
            # die Anzeige-Liste gedreht. Die Bundlogik selbst bleibt unverändert.
            return list(reversed(labels))
    return [str(label).replace('<br>', ' ').strip()]


def _pdf_truncate_to_width(c, text: str, max_width: float, font_name: str, font_size: float) -> str:
    """Kürzt Text so, dass er ungefähr in die Box passt."""
    text = str(text or '').strip()
    if not text:
        return ''
    if c.stringWidth(text, font_name, font_size) <= max_width:
        return text
    ell = '...'
    available = max_width - c.stringWidth(ell, font_name, font_size)
    if available <= 0:
        return ''
    result = ''
    for ch in text:
        if c.stringWidth(result + ch, font_name, font_size) > available:
            break
        result += ch
    return result + ell if result else ''


def _pdf_draw_label_lines(c, rx: float, ry: float, rw: float, rh: float, lines: List[str], view: str, ghost: bool = False) -> bool:
    """Zeichnet Beschriftungen ohne Überlappung innerhalb eines Rechtecks.

    Rückgabe: True wenn mindestens ein Text gezeichnet wurde.
    """
    lines = [str(line).strip() for line in lines if str(line).strip()]
    if not lines:
        return False
    # V106: in Stirn-/Seitenansichten Beschriftung früher zulassen, damit die Elemente nicht unbeschriftet wirken.
    if view in ('front', 'back', 'side', 'side_left', 'side_right'):
        if rw < 7 or rh < 4:
            return False
    elif rw < 12 or rh < 7:
        return False

    from reportlab.lib import colors
    font_name = 'Helvetica'
    n = len(lines)
    drawn = False
    if n == 1:
        # V110: Beschriftung etwas grösser, aber weiterhin innerhalb der Elemente.
        font_size = max(3.5, min(6.2, rw / max(8, len(lines[0]) * 1.72), rh * 0.54))
        c.setFont(font_name, font_size)
        txt = _pdf_truncate_to_width(c, lines[0], max(4, rw - 4), font_name, font_size)
        if txt:
            tx = rx + rw / 2
            ty = ry + rh / 2 - font_size / 3
            tw = c.stringWidth(txt, font_name, font_size)
            c.saveState()
            if ghost:
                # V125: Nummern auf transparenten/dahinterliegenden Elementen bleiben sichtbar,
                # aber ebenfalls dezent. Keine harte weisse Box, damit klar bleibt: hinten/teilweise verdeckt.
                c.setFillColor(colors.HexColor('#777777'))
                try:
                    c.setFillAlpha(0.72)
                except Exception:
                    pass
                c.drawCentredString(tx, ty, txt)
            else:
                # V120: kleine weisse Hinterlegung, damit BE-Nummern auf hellen/
                # schmalen Elementen sichtbar bleiben, ohne pauschal doppelt zu schreiben.
                from reportlab.lib import colors as _label_colors
                c.setFillColor(_label_colors.white)
                c.rect(tx - tw / 2 - 1.0, ty - 0.8, tw + 2.0, font_size + 1.5, stroke=0, fill=1)
                c.setFont(font_name, font_size)
                c.setFillColor(colors.black)
                c.drawCentredString(tx, ty, txt)
            c.restoreState()
            drawn = True
        return drawn

    # Mehrere Nummern im Bund: vertikal von unten nach oben, Reihenfolge = Verladereihenfolge.
    font_size = min(5.8, max(2.7, (rh - 3) / max(1, n) * 0.88))
    line_step = max(font_size * 1.05, (rh - 4) / max(1, n))
    total_h = line_step * (n - 1)
    start_y = ry + rh / 2 - total_h / 2
    c.setFont(font_name, font_size)
    c.setFillColor(colors.HexColor('#777777') if ghost else colors.black)
    try:
        if ghost:
            c.setFillAlpha(0.72)
    except Exception:
        pass
    for i, line in enumerate(lines):
        yy = start_y + i * line_step - font_size / 3
        if yy < ry + 1 or yy > ry + rh - font_size:
            continue
        txt = _pdf_truncate_to_width(c, line, max(4, rw - 4), font_name, font_size)
        if txt:
            c.drawCentredString(rx + rw / 2, yy, txt)
            drawn = True
    return drawn


def _pdf_label_fits_inside(c, rx: float, ry: float, rw: float, rh: float, lines: List[str], view: str) -> bool:
    """Prüft nur, ob eine Beschriftung in die Box passt - ohne zu zeichnen."""
    lines = [str(v).strip() for v in lines if str(v).strip()]
    if not lines:
        return True
    if view in ('front', 'back', 'side', 'side_left', 'side_right'):
        if rw < 7 or rh < 4:
            return False
    elif rw < 12 or rh < 7:
        return False
    font_name = 'Helvetica'
    if len(lines) == 1:
        font_size = max(3.5, min(6.2, rw / max(8, len(lines[0]) * 1.72), rh * 0.54))
        return bool(_pdf_truncate_to_width(c, lines[0], max(4, rw - 4), font_name, font_size))
    font_size = min(5.8, max(2.7, (rh - 3) / max(1, len(lines)) * 0.88))
    return font_size >= 2.7 and rh >= max(5.0, len(lines) * font_size * 0.85)


def _pdf_draw_priority_label(c, rx: float, ry: float, rw: float, rh: float, lines: List[str], view: str, ghost: bool = False) -> None:
    """V119: Nur unlesbare/schmale Elemente extern beschriften.

    V118 hatte die Nummern pauschal nochmals über alle Elemente geschrieben; dadurch
    entstanden doppelte und übereinanderliegende Texte. Neu bleibt die normale
    Innenbeschriftung einmalig. Nur wenn die Box zu klein ist, wird aussen ein
    kleines weisses Textfeld mit Führungslinie gesetzt.
    """
    from reportlab.lib import colors
    lines = [str(v).strip() for v in lines if str(v).strip()]
    if not lines or view not in ('front', 'back', 'side', 'side_left', 'side_right'):
        return
    if _pdf_label_fits_inside(c, rx, ry, rw, rh, lines, view):
        return

    label = ' / '.join(lines[:2])
    if len(label) > 18:
        label = label[:15] + '...'
    font_name = 'Helvetica'
    font_size = 4.8
    c.saveState()
    c.setFont(font_name, font_size)
    text_w = c.stringWidth(label, font_name, font_size)
    tx = rx + rw / 2.0
    ty = ry + rh + 3.0
    if ghost:
        c.setFillColor(colors.HexColor('#eeeeee'))
        try:
            c.setFillAlpha(0.55)
        except Exception:
            pass
    else:
        c.setFillColor(colors.white)
    c.rect(tx - text_w / 2.0 - 1.3, ty - 1.0, text_w + 2.6, font_size + 1.8, stroke=0, fill=1)
    try:
        c.setFillAlpha(1.0)
    except Exception:
        pass
    c.setStrokeColor(colors.HexColor('#888888') if ghost else colors.black)
    c.setLineWidth(0.22 if ghost else 0.25)
    if ghost:
        c.setDash(2, 2)
    c.line(rx + rw / 2.0, ry + rh, tx, ty - 0.6)
    if ghost:
        c.setDash()
    c.setFillColor(colors.HexColor('#777777') if ghost else colors.black)
    c.drawCentredString(tx, ty, label)
    c.restoreState()


def _pdf_add_visible_spacer_rows(rows: pd.DataFrame, platform: pd.Series, view: str) -> pd.DataFrame:
    """Ergänzt Kantholz und Einlagen als sichtbare Hilfszeilen für PDF-Ansichten.

    Grund: Im Ladeplan BSD werden Kantholz und Bundeinlagen als eigene Lagen
    geführt. Damit Pritschenplan und Ladeplan zusammenpassen, müssen diese
    Hölzer auch in den Seiten-/Vorder-/Rückansichten gezeichnet werden.
    In der Draufsicht werden sie nicht gezeichnet, weil sie von oben nicht
    sichtbar sind, sobald Bauteile darüber liegen.
    """
    if rows is None or rows.empty or view in ('top', 'top_rotated'):
        return rows

    base_height = safe_number(platform.get('Kantholz_erste_Lage_mm'), 0.0)
    bundle_spacer = safe_number(platform.get('Einlage_zwischen_Lagen_mm'), 0.0)
    general_spacer = safe_number(platform.get('Einlage_allgemein_mm'), 0.0)

    helpers = []
    required_cols = set(rows.columns)

    def helper_row(source: Optional[pd.Series], typ: str, label: str, x: float, y: float, z: float, lx: float, by: float, hz: float) -> Dict[str, Any]:
        base = {col: '' for col in required_cols}
        if source is not None:
            for col in required_cols:
                try:
                    base[col] = source.get(col, '')
                except Exception:
                    pass
        base.update({
            'Typ': typ,
            'Einheit_ID': label,
            'Bauteile': label,
            'Bauteile_Liste': label,
            'Ansicht_Label': label,
            'Ansicht_Liste': label,
            'X_mm': float(x),
            'Y_mm': float(y),
            'Z_mm': float(z),
            'Länge_mm': float(lx),
            'Breite_mm': float(by),
            'Höhe_mm': float(hz),
            'Gewicht_kg': 0.0,
        })
        return base

    # V118: Kantholz erste Lage weiterhin längs als einfache Unterlage anzeigen,
    # aber nur über die physische Pritschenlänge. Im Überhang vorne/hinten darf
    # das Kantholz weder optisch noch fachlich als durchgehendes Auflager wirken.
    if base_height > 0:
        base_len = safe_number(platform.get('Länge_mm'), 0.0)
        over_back = safe_number(platform.get('Überhang_hinten_mm'), 0.0)
        min_y = safe_number(rows['Y_mm'].min(), 0.0)
        max_y = safe_number((rows['Y_mm'] + rows['Breite_mm']).max(), min_y)
        if base_len > 0 and max_y > min_y:
            helpers.append(helper_row(None, 'Kantholz', _fmt_bsd_mm_label('Kantholz', base_height), over_back, min_y, 0.0, base_len, max(0.0, max_y - min_y), base_height))

    # Zwischenlagen: vor allem Bundeinlage/Lagenholz zwischen separaten Bundlagen.
    # Die Positionen entsprechen den Z-Sprüngen im Ladeplan BSD.
    existing = set()
    for _, r in rows.iterrows():
        z = safe_number(r.get('Z_mm'), 0.0)
        if z <= base_height + 0.1:
            continue
        typ = str(r.get('Typ', '') or '').strip()
        spacer_h = 0.0
        spacer_label = ''
        spacer_type = ''
        if typ == 'Bund' and bundle_spacer > 0:
            spacer_h = bundle_spacer
            spacer_label = _fmt_bsd_mm_label('Einlage', spacer_h)
            spacer_type = 'Bundeinlage'
        elif general_spacer > 0:
            spacer_h = general_spacer
            spacer_label = _fmt_bsd_mm_label('Einlage', spacer_h)
            spacer_type = 'Einlage'
        if spacer_h <= 0:
            continue
        z_spacer = round(max(0.0, z - spacer_h), 1)
        key = (
            round(safe_number(r.get('X_mm')), 1),
            round(safe_number(r.get('Y_mm')), 1),
            round(z_spacer, 1),
            round(safe_number(r.get('Länge_mm')), 1),
            round(safe_number(r.get('Breite_mm')), 1),
            spacer_type,
        )
        if key in existing:
            continue
        existing.add(key)
        helpers.append(helper_row(r, spacer_type, spacer_label, safe_number(r.get('X_mm')), safe_number(r.get('Y_mm')), z_spacer, safe_number(r.get('Länge_mm')), safe_number(r.get('Breite_mm')), spacer_h))

    if not helpers:
        return rows
    return pd.concat([rows, pd.DataFrame(helpers)], ignore_index=True, sort=False)


def _pdf_draw_underbau_blocks(c, rx: float, ry: float, rw: float, rh: float, view: str, label: str) -> None:
    """Zeichnet ein transparentes Auflager mit deutlich sichtbarem X."""
    from reportlab.lib import colors
    if rw <= 0 or rh <= 0:
        return
    c.saveState()
    c.setStrokeColor(colors.HexColor('#444444'))
    c.setFillColor(colors.HexColor('#9ec5e8'))
    c.setLineWidth(0.55)
    try:
        c.setFillAlpha(0.22)
        c.setStrokeAlpha(0.90)
    except Exception:
        pass
    c.rect(rx, ry, rw, rh, stroke=1, fill=1)
    c.setLineWidth(max(0.7, min(1.2, 0.05 * max(rw, rh))))
    c.line(rx, ry, rx + rw, ry + rh)
    c.line(rx, ry + rh, rx + rw, ry)
    try:
        c.setFillAlpha(1.0)
        c.setStrokeAlpha(1.0)
    except Exception:
        pass
    c.restoreState()

def _pdf_draw_view_orientation_helpers(c, ox: float, oy: float, draw_w: float, draw_h: float, view: str, front_at_x_max: bool, left_at_y_max: bool) -> None:
    """Kleine Bezugsmarken, damit Seiten-/Vorder-/Rückansicht besser zusammen gelesen werden können."""
    from reportlab.lib import colors
    c.saveState()
    c.setStrokeColor(colors.grey)
    c.setFillColor(colors.black)
    c.setLineWidth(0.35)
    c.setDash(2, 2)
    # Mittellinie als Bezug: Bei Seitenansicht wird die echte Pritschenmitte
    # separat aus der Plattformgeometrie gezeichnet. Nicht die Ansichtsmitte verwenden,
    # weil diese bei Überhang nicht der Pritschenmitte entspricht.
    if view in ('front', 'back'):
        c.line(ox + draw_w / 2.0, oy, ox + draw_w / 2.0, oy + draw_h)
    c.setDash()
    c.setFont('Helvetica', 5.8)

    if view in ('side', 'side_left', 'side_right'):
        left_lbl = 'Hinten' if front_at_x_max else 'Vorne'
        right_lbl = 'Vorne' if front_at_x_max else 'Hinten'
        c.drawString(ox, oy + draw_h + 2.5, left_lbl)
        c.drawRightString(ox + draw_w, oy + draw_h + 2.5, right_lbl)
    if view == 'top':
        left_lbl = 'Hinten' if front_at_x_max else 'Vorne'
        right_lbl = 'Vorne' if front_at_x_max else 'Hinten'
        c.drawString(ox, oy + draw_h + 2.5, left_lbl)
        c.drawRightString(ox + draw_w, oy + draw_h + 2.5, right_lbl)
        c.drawCentredString(ox + draw_w / 2.0, oy + draw_h + 2.5, 'Mitte X')
        top_side = 'Links' if left_at_y_max else 'Rechts'
        bottom_side = 'Rechts' if left_at_y_max else 'Links'
        c.drawCentredString(ox + draw_w / 2.0, oy + draw_h + 10.5, top_side)
        c.drawCentredString(ox + draw_w / 2.0, oy - 14.5, bottom_side)
    if view == 'top_rotated':
        top_lbl = 'Vorne' if front_at_x_max else 'Hinten'
        bottom_lbl = 'Hinten' if front_at_x_max else 'Vorne'
        left_side = 'Links' if left_at_y_max else 'Rechts'
        right_side = 'Rechts' if left_at_y_max else 'Links'
        c.drawCentredString(ox + draw_w / 2.0, oy + draw_h + 2.5, top_lbl)
        c.drawCentredString(ox + draw_w / 2.0, oy - 8.5, bottom_lbl)
        c.drawString(ox, oy + draw_h + 2.5, left_side)
        c.drawRightString(ox + draw_w, oy + draw_h + 2.5, right_side)
    if view == 'back':
        # Blick von hinten nach vorne: links/rechts wie am Fahrzeug in Fahrtrichtung.
        left_lbl = 'Links' if left_at_y_max else 'Rechts'
        right_lbl = 'Rechts' if left_at_y_max else 'Links'
        c.drawString(ox, oy + draw_h + 2.5, left_lbl)
        c.drawRightString(ox + draw_w, oy + draw_h + 2.5, right_lbl)
        c.drawCentredString(ox + draw_w / 2.0, oy + draw_h + 2.5, 'Mittelachse')
    if view == 'front':
        # Blick von vorne nach hinten: links/rechts erscheint gespiegelt.
        left_lbl = 'Rechts' if left_at_y_max else 'Links'
        right_lbl = 'Links' if left_at_y_max else 'Rechts'
        c.drawString(ox, oy + draw_h + 2.5, left_lbl)
        c.drawRightString(ox + draw_w, oy + draw_h + 2.5, right_lbl)
        c.drawCentredString(ox + draw_w / 2.0, oy + draw_h + 2.5, 'Mittelachse')
    c.restoreState()


def _pdf_filter_rows_for_side_view(rows: pd.DataFrame, platform: pd.Series, view: str, left_at_y_max: bool = False) -> pd.DataFrame:
    """Filtert Seitenansichten auf die wirklich sichtbare Breiten-Seite.

    Dadurch laufen linke und rechte Stapel in der Seitenansicht nicht mehr
    optisch ineinander. Breite/mittige Elemente bleiben in beiden Seitenansichten sichtbar.
    """
    if rows is None or rows.empty or view not in ('side', 'side_left', 'side_right'):
        return rows
    width = safe_number(platform.get('Breite_mm'), 0.0)
    if width <= 0:
        return rows
    center = width / 2.0

    # Welche physische Seite schaut diese Ansicht an?
    view_from_y_min = (view in ('side', 'side_left') and not left_at_y_max) or (view == 'side_right' and left_at_y_max)

    keep = []
    for _, row in rows.iterrows():
        y0 = safe_number(row.get('Y_mm'))
        by = safe_number(row.get('Breite_mm'))
        y1 = y0 + by
        y_mid = y0 + by / 2.0
        spans_center = y0 < center < y1
        is_wide = by >= width * 0.75
        if is_wide or spans_center:
            keep.append(True)
        elif view_from_y_min:
            keep.append(y_mid <= center)
        else:
            keep.append(y_mid >= center)

    return rows.loc[keep].copy()


def _pdf_dim_line_h(c, x0: float, x1: float, y: float, label: str, tick: float = 4.0) -> None:
    """Einfache horizontale Masslinie für PDF-Ansichten."""
    from reportlab.lib import colors
    if x1 < x0:
        x0, x1 = x1, x0
    if abs(x1 - x0) < 2:
        return
    c.saveState()
    c.setStrokeColor(colors.black)
    c.setFillColor(colors.black)
    c.setLineWidth(0.35)
    c.line(x0, y, x1, y)
    c.line(x0, y - tick, x0, y + tick)
    c.line(x1, y - tick, x1, y + tick)
    c.setFont('Helvetica', 6.2)
    c.drawCentredString((x0 + x1) / 2.0, y + 2.0, label)
    c.restoreState()


def _pdf_dim_line_v(c, x: float, y0: float, y1: float, label: str, tick: float = 4.0) -> None:
    """Einfache vertikale Masslinie für PDF-Ansichten."""
    from reportlab.lib import colors
    if y1 < y0:
        y0, y1 = y1, y0
    if abs(y1 - y0) < 2:
        return
    c.saveState()
    c.setStrokeColor(colors.black)
    c.setFillColor(colors.black)
    c.setLineWidth(0.35)
    c.line(x, y0, x, y1)
    c.line(x - tick, y0, x + tick, y0)
    c.line(x - tick, y1, x + tick, y1)
    c.translate(x + 6.0, (y0 + y1) / 2.0)
    c.rotate(90)
    c.setFont('Helvetica', 6.2)
    c.drawCentredString(0, 0, label)
    c.restoreState()


def _pdf_project_x_range_for_side(x0: float, x1: float, eff_length: float, view: str, left_at_y_max: bool = False) -> Tuple[float, float]:
    """Projiziert eine X-Strecke analog zur Seitenansicht.

    V102: Linke und rechte Seitenansicht behalten dieselbe Längsrichtung,
    damit die Ladung nicht seitlich springt und beide Ansichten in Flucht bleiben.
    """
    return x0, x1


def _pdf_real_load_rows_for_dimensions(rows: pd.DataFrame) -> pd.DataFrame:
    """Bauteile/Bunde für Bemassung, ohne Hilfsteile wie Kantholz und Einlagen."""
    if rows is None or rows.empty:
        return pd.DataFrame(columns=getattr(rows, 'columns', []))
    typ_series = rows.get('Typ', pd.Series(dtype=str)).astype(str)
    skip = ['Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz', 'Unterbau']
    return rows[~typ_series.isin(skip)].copy()


def _pdf_front_back_end_groups(rows: pd.DataFrame, load_x0: float, load_x1: float, front_at_x_max: bool = False) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Trennt für Stirnansichten sichtbares Endbild und gegenüberliegende Schraffur.

    - back: hintere Elemente normal, vordere Elemente schraffiert
    - front: vordere Elemente normal, hintere Elemente schraffiert
    Die echte Verladung bleibt unberührt; es geht nur um die Darstellung.
    """
    if rows is None or rows.empty:
        return rows, pd.DataFrame(columns=rows.columns if rows is not None else [])
    if load_x1 <= load_x0:
        return rows.copy(), pd.DataFrame(columns=rows.columns)
    split_x = (load_x0 + load_x1) / 2.0
    visible_mask = []
    for _, row in rows.iterrows():
        x0 = safe_number(row.get('X_mm'))
        lx = safe_number(row.get('Länge_mm'))
        x_mid = x0 + lx / 2.0
        is_front_half = x_mid >= split_x if front_at_x_max else x_mid <= split_x
        visible_mask.append(is_front_half)
    visible_mask = pd.Series(visible_mask, index=rows.index)
    visible = rows.loc[visible_mask].copy()
    ghost = rows.loc[~visible_mask].copy()
    return visible, ghost


def _pdf_draw_hatched_overlay(c, rx: float, ry: float, rw: float, rh: float, spacing: float = 6.0) -> None:
    """Einfache Schraffur für überlagerte Gegenansichts-Elemente."""
    from reportlab.lib import colors
    c.saveState()
    c.setStrokeColor(colors.HexColor('#8f8f8f'))
    c.setLineWidth(0.3)
    # diagonale Linien fuer die Schraffur.
    start = -rh
    while start < rw:
        x0 = rx + max(start, 0)
        y0 = ry + max(-start, 0)
        x1 = rx + min(start + rh, rw)
        y1 = ry + min(rh, rw - start)
        c.line(x0, y0, x1, y1)
        start += spacing
    c.restoreState()


def _pdf_rects_overlap_data(a: Tuple[float, float, float, float], b: Tuple[float, float, float, float]) -> bool:
    """Prüft Überlappung zweier Rechtecke in Projektionskoordinaten."""
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return ax1 > bx0 and bx1 > ax0 and ay1 > by0 and by1 > ay0


def _pdf_subtract_rect_by_rects(rect: Tuple[float, float, float, float], blockers: List[Tuple[float, float, float, float]]) -> List[Tuple[float, float, float, float]]:
    """Sichtbare Restflächen eines Rechtecks nach Abzug näherer Rechtecke.

    Die Ausgabe bleibt in einfachen achsparallelen Rechteckstücken. Das reicht für
    die Stirnansicht: verdeckte Teile fallen weg, nur noch sichtbare Randstücke
    hinterer Elemente können schraffiert gezeichnet werden.
    """
    x0, y0, x1, y1 = rect
    if x1 <= x0 or y1 <= y0:
        return []
    relevant = []
    xs = [x0, x1]
    ys = [y0, y1]
    for bx0, by0, bx1, by1 in blockers:
        cx0, cy0 = max(x0, bx0), max(y0, by0)
        cx1, cy1 = min(x1, bx1), min(y1, by1)
        if cx1 <= cx0 or cy1 <= cy0:
            continue
        relevant.append((cx0, cy0, cx1, cy1))
        xs.extend([cx0, cx1])
        ys.extend([cy0, cy1])
    if not relevant:
        return [rect]

    xs = sorted(set(round(v, 4) for v in xs))
    ys = sorted(set(round(v, 4) for v in ys))
    pieces: List[Tuple[float, float, float, float]] = []
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            sx0, sx1 = xs[i], xs[i + 1]
            sy0, sy1 = ys[j], ys[j + 1]
            if sx1 <= sx0 or sy1 <= sy0:
                continue
            mx, my = (sx0 + sx1) / 2.0, (sy0 + sy1) / 2.0
            covered = any(bx0 <= mx <= bx1 and by0 <= my <= by1 for bx0, by0, bx1, by1 in relevant)
            if not covered:
                pieces.append((sx0, sy0, sx1, sy1))
    return pieces


def _pdf_platform_load_axis_values(placements: pd.DataFrame, platform: pd.Series) -> Dict[str, float]:
    """Ermittelt die für PDF-Massstab relevanten echten Ladeachsen je Pritsche."""
    base_length = safe_number(platform.get('Länge_mm'))
    over_front_allowed = safe_number(platform.get('Überhang_vorne_mm'))
    over_back_allowed = safe_number(platform.get('Überhang_hinten_mm'))
    platform_x0 = over_back_allowed
    platform_x1 = over_back_allowed + base_length
    width = safe_number(platform.get('Breite_mm'))
    pname = str(platform.get('Pritsche', ''))
    rows = placements[placements.get('Pritsche', pd.Series(dtype=str)).astype(str) == pname].copy() if placements is not None and not placements.empty else pd.DataFrame()
    if not rows.empty:
        rows = rows[rows.get('X_mm', pd.Series(dtype=float)).notna() & rows.get('Y_mm', pd.Series(dtype=float)).notna() & rows.get('Z_mm', pd.Series(dtype=float)).notna()].copy()
    dim_rows = _pdf_real_load_rows_for_dimensions(rows) if rows is not None and not rows.empty else pd.DataFrame()
    if dim_rows is not None and not dim_rows.empty:
        load_x0 = safe_number(dim_rows['X_mm'].min(), 0.0)
        load_x1 = safe_number((dim_rows['X_mm'] + dim_rows['Länge_mm']).max(), 0.0)
        load_y0 = safe_number(dim_rows['Y_mm'].min(), 0.0)
        load_y1 = safe_number((dim_rows['Y_mm'] + dim_rows['Breite_mm']).max(), 0.0)
        used_hei = safe_number((dim_rows['Z_mm'] + dim_rows['Höhe_mm']).max(), 0.0)
    else:
        load_x0 = platform_x0
        load_x1 = platform_x1
        load_y0 = 0.0
        load_y1 = width
        used_hei = 0.0
    visible_x0 = min(load_x0, platform_x0)
    visible_x1 = max(load_x1, platform_x1)
    return {
        'visible_x0': float(visible_x0),
        'visible_x1': float(visible_x1),
        'visible_len': max(float(visible_x1 - visible_x0), 1.0),
        'width_axis': max(float(width), float(load_y1), 1.0),
        'height_axis': max(float(used_hei), 1.0),
    }


def _pdf_build_scale_context(placements: pd.DataFrame, platforms: pd.DataFrame) -> Dict[str, float]:
    """V116: stabiler PDF-Massstab innerhalb eines Pritschenplans.

    Die Ansichten werden nicht mehr je Seite maximal aufgeblasen. Seiten- und
    Stirnansichten nutzen über alle Fuhren denselben Höhenmassstab; die
    Seiten-/Draufsicht nutzt außerdem eine stabile Längenachse. Dadurch sind
    niedrige Fuhren optisch wirklich niedriger und Fuhren bleiben vergleichbar.
    """
    values: List[Dict[str, float]] = []
    if platforms is not None and not platforms.empty:
        for _, prow in platforms.iterrows():
            values.append(_pdf_platform_load_axis_values(placements, prow))
    if not values:
        return {'side_data_w': 1.0, 'height_data_h': 1.0, 'front_data_w': 1.0, 'top_data_h': 1.0}
    side_data_w = max(v.get('visible_len', 1.0) for v in values)
    height_data_h = max(v.get('height_axis', 1.0) for v in values)
    front_data_w = max(v.get('width_axis', 1.0) for v in values)
    return {
        'side_data_w': max(side_data_w, 1.0),
        'height_data_h': max(height_data_h, 1.0),
        'front_data_w': max(front_data_w, 1.0),
        'top_data_h': max(side_data_w, 1.0),
    }


def _pdf_selective_recalc_center_metrics(placements: pd.DataFrame, platform: pd.Series) -> Dict[str, float]:
    """Kleine Kontrolle für selektive Neuberechnung: Lage-Mittelpunkt zur Pritsche."""
    rows = _pdf_real_load_rows_for_dimensions(placements) if placements is not None and not placements.empty else pd.DataFrame()
    if rows is None or rows.empty:
        return {}
    base_length = safe_number(platform.get('Länge_mm'))
    over_front_allowed = safe_number(platform.get('Überhang_vorne_mm'))
    over_back_allowed = safe_number(platform.get('Überhang_hinten_mm'))
    platform_x0 = over_back_allowed
    platform_x1 = over_back_allowed + base_length
    load_x0 = safe_number(rows['X_mm'].min(), 0.0)
    load_x1 = safe_number((rows['X_mm'] + rows['Länge_mm']).max(), 0.0)
    load_center = (load_x0 + load_x1) / 2.0
    platform_center = (platform_x0 + platform_x1) / 2.0
    return {
        'Ladung_Mitte_mm': round(load_center, 1),
        'Pritsche_Mitte_mm': round(platform_center, 1),
        'Abweichung_zur_Pritschenmitte_mm': round(load_center - platform_center, 1),
        'Überhang_hinten_mm': round(max(platform_x0 - load_x0, 0.0), 1),
        'Überhang_vorne_mm': round(max(load_x1 - platform_x1, 0.0), 1),
    }


def _pdf_draw_view(c, placements: pd.DataFrame, platform: pd.Series, x: float, y: float, w: float, h: float, view: str, title: str, front_at_x_max: bool = False, left_at_y_max: bool = False, bundle_overview_only: bool = False, show_dimensions: bool = True, scale_context: Optional[Dict[str, float]] = None) -> None:
    """Zeichnet eine PDF-Ansicht mit Pritschen- und Ladungsabmessungen.

    V104:
    - Linke/rechte Seitenansicht bleiben in gleicher Längs-Flucht.
    - Die Zeichnung nutzt den tatsächlich belegten Laderaum statt den ganzen möglichen Maximalraum.
    - Draufsicht kann 90° gedreht als eigene rechte Spalte gezeichnet werden.
    - Keine Änderung an Verladelogik oder Bauteilpositionen.
    """
    from reportlab.lib import colors

    base_length = safe_number(platform.get('Länge_mm'))
    over_front_allowed = safe_number(platform.get('Überhang_vorne_mm'))
    over_back_allowed = safe_number(platform.get('Überhang_hinten_mm'))
    eff_length = base_length + over_front_allowed + over_back_allowed
    platform_x0 = over_back_allowed
    platform_x1 = over_back_allowed + base_length
    width = safe_number(platform.get('Breite_mm'))
    max_height = safe_number(platform.get('Max_Höhe_mm'))
    pname = str(platform.get('Pritsche', ''))

    rows = placements[placements['Pritsche'].astype(str) == pname].copy()
    rows = rows[rows['X_mm'].notna() & rows['Y_mm'].notna() & rows['Z_mm'].notna()].copy()
    dim_rows = _pdf_real_load_rows_for_dimensions(rows)

    if not dim_rows.empty:
        load_x0 = safe_number(dim_rows['X_mm'].min(), 0.0)
        load_x1 = safe_number((dim_rows['X_mm'] + dim_rows['Länge_mm']).max(), 0.0)
        load_y0 = safe_number(dim_rows['Y_mm'].min(), 0.0)
        load_y1 = safe_number((dim_rows['Y_mm'] + dim_rows['Breite_mm']).max(), 0.0)
        used_len = max(load_x1 - load_x0, 0.0)
        used_wid = max(load_y1 - load_y0, 0.0)
        used_hei = safe_number((dim_rows['Z_mm'] + dim_rows['Höhe_mm']).max(), 0.0)
    else:
        load_x0 = load_x1 = load_y0 = load_y1 = used_len = used_wid = used_hei = 0.0

    # Sichtbarer X-Ausschnitt = tatsächliche Ladung + physische Pritsche.
    # Damit schrumpft die Darstellung nicht wegen ungenutzter Maximal-Überhangreserve.
    if used_len > 0:
        visible_x0 = min(load_x0, platform_x0)
        visible_x1 = max(load_x1, platform_x1)
    else:
        visible_x0 = min(platform_x0, platform_x1)
        visible_x1 = max(platform_x0, platform_x1)
    visible_len = max(visible_x1 - visible_x0, 1.0)

    over_back_actual = max(platform_x0 - load_x0, 0.0) if used_len > 0 else 0.0
    over_front_actual = max(load_x1 - platform_x1, 0.0) if used_len > 0 else 0.0

    ghost_rows = pd.DataFrame(columns=rows.columns)

    if view in ('top', 'top_rotated') and not rows.empty:
        typ_series = rows.get('Typ', pd.Series(dtype=str)).astype(str)
        rows = rows[~typ_series.isin(['Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'])].copy()
    elif view in ('side', 'side_left', 'side_right') and not rows.empty:
        rows_all_for_side = rows.copy()
        rows_visible = _pdf_filter_rows_for_side_view(rows_all_for_side, platform, view, left_at_y_max=left_at_y_max)
        ghost_rows = rows_all_for_side.loc[~rows_all_for_side.index.isin(rows_visible.index)].copy()
        rows = rows_visible.copy()
    elif view in ('front', 'back') and not rows.empty:
        # V116: keine pauschale Halbteilung mehr. Die Stirnansicht wird später
        # mit echter Sichtlogik gezeichnet: vordere Flächen normal, nur sichtbar
        # hervorschauende hintere Teilflächen schraffiert, komplett verdeckte
        # Elemente gar nicht.
        rows = rows.copy()

    rows = _pdf_add_visible_spacer_rows(rows, platform, view)
    # Nur Zeichenkopien auflösen; Einlagen vorher aus den unveränderten Bunden
    # ableiten, damit keine zusätzlichen Zwischenhölzer im Bund entstehen.
    if not bundle_overview_only:
        rows = expand_bundle_display_rows(rows, center_bottom=True)
        ghost_rows = expand_bundle_display_rows(ghost_rows, center_bottom=True)

    c.setStrokeColor(colors.black)
    c.setFillColor(colors.white)
    if view in ('top', 'top_rotated'):
        c.rect(x - 1, y + h + 4, min(max(w, 90), 220), 10, stroke=0, fill=1)
        title_y = y + h + 7
    else:
        c.rect(x - 1, y + h + 10, min(max(w, 90), 220), 11, stroke=0, fill=1)
        title_y = y + h + 13
    c.setFillColor(colors.black)
    c.setFont('Helvetica-Bold', 9.4)
    c.drawString(x, title_y, title)

    view_x_offset = 0.0
    view_y_offset = 0.0
    scale_context = scale_context or {}
    stable_side_w = max(float(scale_context.get('side_data_w', 0.0) or 0.0), visible_len, 1.0)
    stable_height_h = max(float(scale_context.get('height_data_h', 0.0) or 0.0), used_hei, 1.0)
    stable_front_w = max(float(scale_context.get('front_data_w', 0.0) or 0.0), width, load_y1, 1.0)
    stable_top_h = max(float(scale_context.get('top_data_h', 0.0) or 0.0), visible_len, 1.0)

    if view == 'top':
        data_w = stable_side_w
        data_h = max(width, load_y1, 1.0)
        view_x_offset = (visible_x0 + visible_x1) / 2.0 - data_w / 2.0
    elif view == 'top_rotated':
        data_w = stable_front_w
        data_h = stable_top_h
        view_x_offset = -max(0.0, data_w - max(width, load_y1, 1.0)) / 2.0
        view_y_offset = (visible_x0 + visible_x1) / 2.0 - data_h / 2.0
    elif view in ('side', 'side_left', 'side_right'):
        data_w = stable_side_w
        data_h = stable_height_h
        view_x_offset = (visible_x0 + visible_x1) / 2.0 - data_w / 2.0
    else:
        data_w = stable_front_w
        data_h = stable_height_h
        view_x_offset = -max(0.0, data_w - max(width, load_y1, 1.0)) / 2.0

    scale = min(w / max(data_w, 1.0), h / max(data_h, 1.0))
    # V116: stabiler Massstab. Seiten-/Stirnansicht nutzen denselben
    # Höhenmassstab über den gesamten PDF-Plan; X bleibt je Ansicht getrennt,
    # aber ebenfalls mit stabiler Achse. Dadurch springt die Darstellung nicht
    # abhängig davon, wie viel Platz eine einzelne Fuhre gerade füllt.
    if view in ('side', 'side_left', 'side_right', 'front', 'back'):
        scale_x = w / max(data_w, 1.0)
        scale_y = h / max(data_h, 1.0)
    else:
        scale_x = scale
        scale_y = scale
    draw_w = data_w * scale_x
    draw_h = data_h * scale_y
    ox = x
    oy = y

    def tx(px: float) -> float:
        return ox + (px - view_x_offset) * scale_x

    def ty(py: float) -> float:
        return oy + (py - view_y_offset) * scale_y

    c.setStrokeColor(colors.black)
    c.setFillColor(colors.white)
    c.setLineWidth(0.85)
    c.rect(ox, oy, draw_w, draw_h, stroke=1, fill=0)

    if view == 'top':
        px0 = tx(platform_x0)
        px1 = tx(platform_x1)
        c.setFillColor(colors.HexColor('#f0f0f0'))
        c.setStrokeColor(colors.HexColor('#8c8c8c'))
        c.setLineWidth(0.45)
        c.rect(px0, oy, max(px1 - px0, 0.1), draw_h, stroke=1, fill=1)
    elif view == 'top_rotated':
        py0 = ty(platform_x0)
        py1 = ty(platform_x1)
        c.setFillColor(colors.HexColor('#f0f0f0'))
        c.setStrokeColor(colors.HexColor('#8c8c8c'))
        c.setLineWidth(0.45)
        c.rect(ox, py0, draw_w, max(py1 - py0, 0.1), stroke=1, fill=1)
    elif view in ('side', 'side_left', 'side_right'):
        sx0, sx1 = _pdf_project_x_range_for_side(platform_x0, platform_x1, eff_length, view, left_at_y_max=left_at_y_max)
        px0 = tx(sx0)
        px1 = tx(sx1)
        bar_h = 5.0
        c.setFillColor(colors.HexColor('#9b9b9b'))
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.45)
        c.rect(px0, oy - bar_h, max(px1 - px0, 0.1), bar_h, stroke=1, fill=1)
    elif view in ('front', 'back'):
        bar_h = 5.0
        c.setFillColor(colors.HexColor('#9b9b9b'))
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.45)
        c.rect(ox, oy - bar_h, draw_w, bar_h, stroke=1, fill=1)

    _pdf_draw_view_orientation_helpers(c, ox, oy, draw_w, draw_h, view, front_at_x_max, left_at_y_max)

    # V122: echte Pritschenmitte und Schwerpunkt in der Seitenansicht.
    # Diese Hilfslinien werden bewusst erst NACH den Ladeflächen gezeichnet.
    # Sonst überdecken hohe bzw. vollflächige Bauteile die Linien vollständig.
    def draw_side_reference_markers() -> None:
        if used_len <= 0 or view not in ('side', 'side_left', 'side_right'):
            return
        cog_vals_for_view = _load_center_of_gravity_values_for_platform(placements, platform)
        target_x = safe_number(cog_vals_for_view.get('Pritschenmitte_X_mm'), 0.0)
        if target_x > 0:
            sx_mid0, _sx_mid1 = _pdf_project_x_range_for_side(
                target_x, target_x, eff_length, view, left_at_y_max=left_at_y_max
            )
            c.saveState()
            c.setStrokeColor(colors.HexColor('#666666'))
            c.setDash(2, 2)
            c.setLineWidth(0.65)
            c.line(tx(sx_mid0), oy, tx(sx_mid0), oy + draw_h)
            c.setDash()
            c.setFont('Helvetica-Bold', 5.0)
            c.setFillColor(colors.HexColor('#444444'))
            c.drawCentredString(tx(sx_mid0), oy + draw_h + 5.0, 'Mitte P')
            c.restoreState()

        sp_x = safe_number(cog_vals_for_view.get('Schwerpunkt_X_mm'), 0.0)
        if sp_x > 0:
            sx_sp0, _sx_sp1 = _pdf_project_x_range_for_side(
                sp_x, sp_x, eff_length, view, left_at_y_max=left_at_y_max
            )
            c.saveState()
            c.setStrokeColor(colors.HexColor('#111111'))
            c.setDash(5, 2)
            c.setLineWidth(0.9)
            c.line(tx(sx_sp0), oy, tx(sx_sp0), oy + draw_h)
            c.setDash()
            c.setFont('Helvetica-Bold', 5.4)
            c.setFillColor(colors.black)
            c.drawCentredString(tx(sx_sp0), oy + draw_h + 10.5, 'SP')
            c.restoreState()

    if show_dimensions and used_len > 0 and view in ('side', 'side_left', 'side_right'):
        sx0, sx1 = _pdf_project_x_range_for_side(platform_x0, platform_x1, eff_length, view, left_at_y_max=left_at_y_max)
        lx0, lx1 = _pdf_project_x_range_for_side(load_x0, load_x1, eff_length, view, left_at_y_max=left_at_y_max)
        _pdf_dim_line_h(c, tx(sx0), tx(sx1), oy - 12, f'Pritschenlänge {base_length:.0f} mm')
        _pdf_dim_line_h(c, tx(lx0), tx(lx1), oy - 24, f'Ladungslänge {used_len:.0f} mm')
        dim_y = oy - 36
        if over_back_actual > 0:
            bx0, bx1 = _pdf_project_x_range_for_side(load_x0, platform_x0, eff_length, view, left_at_y_max=left_at_y_max)
            _pdf_dim_line_h(c, tx(bx0), tx(bx1), dim_y, f'Überhang hinten {over_back_actual:.0f} mm')
        if over_front_actual > 0:
            fx0, fx1 = _pdf_project_x_range_for_side(platform_x1, load_x1, eff_length, view, left_at_y_max=left_at_y_max)
            _pdf_dim_line_h(c, tx(fx0), tx(fx1), dim_y, f'Überhang vorne {over_front_actual:.0f} mm')
        _pdf_dim_line_v(c, ox + draw_w + 10, oy, oy + min(used_hei, data_h) * scale_y, f'Ladehöhe {used_hei:.0f} mm')

    if show_dimensions and used_wid > 0 and view == 'top':
        _pdf_dim_line_v(c, ox + draw_w + 10, oy, oy + width * scale, f'Pritschenbreite {width:.0f} mm')
        _pdf_dim_line_v(c, ox + draw_w + 27, oy + load_y0 * scale, oy + load_y1 * scale, f'Ladungsbreite {used_wid:.0f} mm')
    if show_dimensions and used_wid > 0 and view == 'top_rotated':
        # Unter der Richtungsangabe "Hinten" zusätzlichen Abstand lassen.
        _pdf_dim_line_h(c, ox, ox + draw_w, oy - 20, f'Pritschenbreite {width:.0f} mm')
        left_px = ox + ((width - load_y1) if left_at_y_max else load_y0) * scale_x
        right_px = ox + ((width - load_y0) if left_at_y_max else load_y1) * scale_x
        _pdf_dim_line_h(c, left_px, right_px, oy - 32, f'Ladungsbreite {used_wid:.0f} mm')

    priority_label_items: List[Tuple[float, float, float, float, List[str], str, bool]] = []
    helper_label_types = {'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz', 'Unterbau'}

    def draw_projected_fragment(row: pd.Series, px: float, py: float, pw: float, ph: float, ghost: bool = False, draw_label: bool = True) -> None:
        rx = ox + (px - view_x_offset) * scale_x
        ry = oy + (py - view_y_offset) * scale_y
        rw = pw * scale_x
        rh = ph * scale_y
        if rw <= 0 or rh <= 0:
            return
        row_typ = str(row.get('Typ', '') or '').strip()
        if ghost:
            c.setFillColor(colors.HexColor('#f4f4f4'))
            c.setStrokeColor(colors.HexColor('#b9b9b9'))
            c.setLineWidth(0.22)
            c.rect(rx, ry, rw, rh, stroke=1, fill=1)
            if view in ('front', 'back'):
                _pdf_draw_hatched_overlay(c, rx, ry, rw, rh, spacing=6.0)
            if draw_label:
                label_lines = _pdf_label_lines(row, view, bundle_overview_only=bundle_overview_only)
                _pdf_draw_label_lines(c, rx, ry, rw, rh, label_lines, view, ghost=True)
                if view in ('front', 'back', 'side', 'side_left', 'side_right') and row_typ not in helper_label_types:
                    priority_label_items.append((rx, ry, rw, rh, label_lines, view, True))
            return
        if row_typ == 'Kantholz':
            c.setFillColor(colors.HexColor('#b8b8b8'))
            c.setStrokeColor(colors.black)
        elif row_typ in ['Bundeinlage', 'Einlage']:
            c.setFillColor(colors.HexColor('#e6e6e6'))
            c.setStrokeColor(colors.grey)
        elif row_typ == 'Unterbau':
            _pdf_draw_underbau_blocks(c, rx, ry, rw, rh, view, str(row.get('Ansicht_Label', row.get('Bauteile', 'Unterbau'))))
            return
        else:
            c.setFillColor(colors.lightgrey)
            c.setStrokeColor(colors.HexColor('#555555'))
        c.setLineWidth(0.52 if row_typ not in ['Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz', 'Unterbau'] else 0.38)
        c.rect(rx, ry, rw, rh, stroke=1, fill=1)
        if draw_label:
            label_lines = _pdf_label_lines(row, view, bundle_overview_only=bundle_overview_only)
            if view in ('top', 'top_rotated'):
                if rw < 28 or rh < 18:
                    label_lines = []
                else:
                    label_lines = label_lines[:1]
            _pdf_draw_label_lines(c, rx, ry, rw, rh, label_lines, view, ghost=False)
            if view in ('front', 'back', 'side', 'side_left', 'side_right') and row_typ not in helper_label_types:
                priority_label_items.append((rx, ry, rw, rh, label_lines, view, False))

    def draw_projected_row(row: pd.Series, ghost: bool = False) -> None:
        px, py, pw, ph, _depth = _pdf_projection_values(row, view, eff_length, width, front_at_x_max, left_at_y_max)
        # Schraffierte/hintere Restflächen sind sichtbar und bekommen ebenfalls
        # eine Beschriftung. Vollständig verdeckte Teile werden vorher entfernt.
        draw_projected_fragment(row, px, py, pw, ph, ghost=ghost, draw_label=True)

    # V116: Stirnansicht mit echter Sichtlogik.
    # Nahe Rechtecke decken entfernte Rechtecke ab; komplett verdeckte Elemente
    # werden nicht gezeichnet. Nur sichtbare Reststücke hinterer Elemente werden
    # schraffiert dargestellt.
    if view in ('front', 'back') and rows is not None and not rows.empty:
        rows['_pdf_sort'] = rows.apply(lambda r: _pdf_visible_sort_value(r, view, eff_length, width, front_at_x_max, left_at_y_max), axis=1)
        rows_front = rows.sort_values(['_pdf_sort', 'Z_mm', 'X_mm', 'Y_mm'], ascending=[False, True, True, True], kind='stable')
        blockers: List[Tuple[float, float, float, float]] = []
        pending_same_depth: List[Tuple[float, float, float, float]] = []
        current_depth: Optional[float] = None

        for _, row in rows_front.iterrows():
            px, py, pw, ph, depth = _pdf_projection_values(row, view, eff_length, width, front_at_x_max, left_at_y_max)
            if current_depth is None or abs(float(depth) - float(current_depth)) > 2.0:
                # Erst wenn die nächste X-Ebene beginnt, blockieren die bereits
                # gezeichneten Rechtecke. Elemente auf derselben Stirnfläche dürfen
                # sich nicht gegenseitig als „dahinter“ schraffieren.
                blockers.extend(pending_same_depth)
                pending_same_depth = []
                current_depth = float(depth)

            rect = (px, py, px + pw, py + ph)
            if pw <= 0 or ph <= 0:
                continue
            row_typ = str(row.get('Typ', '') or '').strip()
            has_front_overlap = any(_pdf_rects_overlap_data(rect, b) for b in blockers)
            pieces = _pdf_subtract_rect_by_rects(rect, blockers)
            if not pieces:
                continue
            is_hatched = bool(has_front_overlap and row_typ not in ['Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz', 'Unterbau'])
            for qx0, qy0, qx1, qy1 in pieces:
                # V116: Schraffur nur, wenn ein näheres Element wirklich Sicht
                # wegnimmt. Schraffierte Restflächen sind weiterhin sichtbar und
                # bekommen deshalb nach Möglichkeit ebenfalls ihre Nummer.
                piece_w = max(0.0, qx1 - qx0)
                piece_h = max(0.0, qy1 - qy0)
                draw_projected_fragment(row, qx0, qy0, piece_w, piece_h, ghost=is_hatched, draw_label=True)
            pending_same_depth.append(rect)
        for lrx, lry, lrw, lrh, llines, lview, lghost in priority_label_items:
            _pdf_draw_priority_label(c, lrx, lry, lrw, lrh, llines, lview, ghost=lghost)
        return

    if view in ('side', 'side_left', 'side_right') and ghost_rows is not None and not ghost_rows.empty:
        ghost_rows['_pdf_sort'] = ghost_rows.apply(lambda r: _pdf_visible_sort_value(r, view, eff_length, width, front_at_x_max, left_at_y_max), axis=1)
        ghost_rows = ghost_rows.sort_values(['_pdf_sort', 'Z_mm', 'X_mm', 'Y_mm'], kind='stable')
        for _, row in ghost_rows.iterrows():
            row_typ = str(row.get('Typ', '') or '').strip()
            if row_typ in ['Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz', 'Unterbau']:
                continue
            draw_projected_row(row, ghost=True)

    if not rows.empty:
        rows['_pdf_sort'] = rows.apply(lambda r: _pdf_visible_sort_value(r, view, eff_length, width, front_at_x_max, left_at_y_max), axis=1)
        rows = rows.sort_values(['_pdf_sort', 'Z_mm', 'X_mm', 'Y_mm'], kind='stable')

    for _, row in rows.iterrows():
        draw_projected_row(row, ghost=False)

    draw_side_reference_markers()

    for lrx, lry, lrw, lrh, llines, lview, lghost in priority_label_items:
        _pdf_draw_priority_label(c, lrx, lry, lrw, lrh, llines, lview, ghost=lghost)

def _bsd_cell_text_for_matrix(value: Any) -> str:
    """Text für eine BSD-Matrixzelle.

    Wichtig:
    - Einlage bleibt sichtbar, weil die gewünschte TXT-Matrix Einlage-Zeilen enthält.
    - Mehrere Einträge in einer Zelle werden kompakt mit / getrennt.
    """
    txt = str(value or '').strip()
    if not txt:
        return ''
    parts = [p.strip() for p in txt.split('\n') if p.strip()]
    return ' / '.join(parts)


def _bsd_label_bundle_prefix(value: str) -> str:
    """Ermittelt Bxx aus einem BSD-Label wie B24:1802."""
    txt = str(value or '').strip()
    m = re.match(r'^(B\d+):', txt)
    return m.group(1) if m else ''


def _bsd_text_matrix_rows(matrix_df: pd.DataFrame) -> Tuple[List[str], List[List[str]]]:
    """Echte 6-Spalten-Zeilenmatrix für BSD.

    Keine Spaltenverdichtung.
    Keine Stapelkästen.
    Einlage-Zeilen werden nur behalten, wenn sie NICHT zwischen zwei Teilen
    desselben Bundes liegen.
    """
    position_cols = _bsd_position_cols()
    raw_rows: List[List[str]] = []
    if matrix_df is None or matrix_df.empty:
        return position_cols, raw_rows

    for _, row in matrix_df.iterrows():
        vals = [_bsd_cell_text_for_matrix(row.get(col, '')) for col in position_cols]
        if any(v.strip() for v in vals):
            raw_rows.append(vals)

    # Schutz gegen optische Bund-Trennung:
    # Einlage in Spalte X fällt weg, wenn direkt davor und danach dieselbe Bundnummer steht.
    cleaned: List[List[str]] = []
    for i, vals in enumerate(raw_rows):
        new_vals = list(vals)
        for ci, value in enumerate(vals):
            low = str(value or '').lower().strip()
            if not low.startswith('einlage'):
                continue
            prev_prefix = ''
            next_prefix = ''
            j = i - 1
            while j >= 0 and not prev_prefix:
                prev_prefix = _bsd_label_bundle_prefix(raw_rows[j][ci])
                if str(raw_rows[j][ci] or '').lower().startswith('einlage'):
                    break
                j -= 1
            j = i + 1
            while j < len(raw_rows) and not next_prefix:
                next_prefix = _bsd_label_bundle_prefix(raw_rows[j][ci])
                if str(raw_rows[j][ci] or '').lower().startswith('einlage'):
                    break
                j += 1
            if prev_prefix and prev_prefix == next_prefix:
                new_vals[ci] = ''
        if any(v.strip() for v in new_vals):
            cleaned.append(new_vals)

    return position_cols, cleaned


def _bsd_excel_inline_einlage_in_previous_cell(matrix_rows: List[List[str]]) -> List[List[str]]:
    """Nur Excel-BSD: Einlage in den vorherigen Bundblock derselben Spalte schreiben.

    Dadurch entsteht keine eigene Tabellenzeile durch "Einlage 40".
    Andere Logik / Positionen bleiben unverändert.
    """
    out: List[List[str]] = []
    for vals in matrix_rows:
        new_vals = list(vals)
        for ci, value in enumerate(vals):
            txt = str(value or '').strip()
            if not txt.lower().startswith('einlage'):
                continue

            target_ri = None
            for ri in range(len(out) - 1, -1, -1):
                prev = str(out[ri][ci] or '').strip()
                if prev and not prev.lower().startswith('einlage'):
                    target_ri = ri
                    break

            if target_ri is not None:
                if txt not in str(out[target_ri][ci]):
                    out[target_ri][ci] = str(out[target_ri][ci]).rstrip() + '\n' + txt
                new_vals[ci] = ''

        if any(str(v or '').strip() for v in new_vals):
            out.append(new_vals)

    return out


def _bsd_excel_variant_b_rows(matrix_rows: List[List[str]]) -> List[List[str]]:
    """Nur Excel-BSD Variante B.

    Einlage bleibt beim Bundblock, aber als kleine Zusatzzeile direkt darunter.
    Keine Rich-Text-Zelle, dadurch Excel-stabil.
    """
    inlined = _bsd_excel_inline_einlage_in_previous_cell(matrix_rows)
    out: List[List[str]] = []

    for vals in inlined:
        base_vals = ['' for _ in vals]
        einlage_vals = ['' for _ in vals]

        for ci, value in enumerate(vals):
            txt = str(value or '').strip()
            if not txt:
                continue

            base_lines: List[str] = []
            einlage_lines: List[str] = []
            for line in txt.split('\n'):
                line_txt = str(line or '').strip()
                if not line_txt:
                    continue
                if line_txt.lower().startswith('einlage'):
                    einlage_lines.append(line_txt)
                else:
                    base_lines.append(line_txt)

            base_vals[ci] = '\n'.join(base_lines)
            einlage_vals[ci] = '\n'.join(einlage_lines)

        if any(v.strip() for v in base_vals):
            out.append(base_vals)
        if any(v.strip() for v in einlage_vals):
            out.append(einlage_vals)

    return out


def _bsd_excel_is_einlage_row(row_values: List[str]) -> bool:
    non_empty = [str(v or '').strip() for v in row_values if str(v or '').strip()]
    return bool(non_empty) and all(v.lower().startswith('einlage') for v in non_empty)


def _bsd_excel_is_bare_part_row(row_values: List[str]) -> bool:
    """Nur Excel-BSD: Zeile enthält nur einzelne Bauteilnummern ohne Bundprefix."""
    non_empty = [str(v or '').strip() for v in row_values if str(v or '').strip()]
    if not non_empty:
        return False
    for v in non_empty:
        # keine Bundzeile, keine Einlage, kein Kantholz
        if v.lower().startswith(('einlage', 'kantholz')):
            return False
        if ':' in v:
            return False
        if not re.fullmatch(r'\d+', v):
            return False
    return True


def _bsd_excel_pair_adjacent_bare_part_rows(matrix_rows: List[List[str]]) -> List[List[str]]:
    """Nur Excel-BSD.

    Einzelbauteile ohne Bundprefix, die links/rechts alternierend auf zwei
    aufeinanderfolgenden Zeilen stehen, werden optisch in eine Zeile gezogen.
    Das reduziert die Luft zwischen den einzelnen Bauteilen, ohne Bundlogik,
    Mitte-Logik oder Einlage-Logik zu ändern.
    """
    out: List[List[str]] = []
    i = 0
    while i < len(matrix_rows):
        current = list(matrix_rows[i])
        if i + 1 < len(matrix_rows):
            nxt = list(matrix_rows[i + 1])
            if _bsd_excel_is_bare_part_row(current) and _bsd_excel_is_bare_part_row(nxt):
                conflict = any(str(current[c] or '').strip() and str(nxt[c] or '').strip() for c in range(min(len(current), len(nxt))))
                if not conflict:
                    merged = [str(current[c] or '').strip() or str(nxt[c] or '').strip() for c in range(len(current))]
                    out.append(merged)
                    i += 2
                    continue
        out.append(current)
        i += 1
    return out


def _bsd_excel_has_bare_part(row_values: List[str]) -> bool:
    """Nur Excel-BSD: Zeile enthält mindestens ein Einzelbauteil ohne Bundprefix."""
    for v in row_values:
        txt = str(v or '').strip()
        if not txt:
            continue
        if txt.lower().startswith(('einlage', 'kantholz')):
            continue
        if ':' in txt:
            continue
        if re.fullmatch(r'\d+', txt):
            return True
    return False


def _bsd_excel_compact_leading_bund_columns(matrix_rows: List[List[str]]) -> List[List[str]]:
    """Nur Excel-BSD, minimaler Eingriff.

    Führende Bundblöcke vor den ersten Einzelbauteilen werden spaltenweise
    nach oben verdichtet. Dadurch liegen z. B. B71 / B72 / B73 oben bündig,
    ohne spätere Bereiche oder die Verladelogik zu verändern.
    """
    if not matrix_rows:
        return matrix_rows

    first_bare_idx = None
    for idx, vals in enumerate(matrix_rows):
        if _bsd_excel_has_bare_part(vals):
            first_bare_idx = idx
            break

    # Ohne Einzelbauteil-Grenze nichts ändern: minimal bleiben.
    if first_bare_idx is None or first_bare_idx <= 0:
        return matrix_rows

    lead = [list(row) for row in matrix_rows[:first_bare_idx]]
    rest = [list(row) for row in matrix_rows[first_bare_idx:]]
    col_count = len(lead[0]) if lead else 0

    # Nur anwenden, wenn im führenden Bereich Bundprefixe vorkommen.
    if not any(':' in str(v or '') for row in lead for v in row):
        return matrix_rows

    columns: List[List[str]] = []
    for ci in range(col_count):
        col_vals = [str(row[ci] or '').strip() for row in lead if str(row[ci] or '').strip()]
        columns.append(col_vals)

    new_len = max((len(c) for c in columns), default=0)
    if new_len <= 0:
        return matrix_rows

    compacted = [['' for _ in range(col_count)] for _ in range(new_len)]
    for ci, col_vals in enumerate(columns):
        for ri, value in enumerate(col_vals):
            compacted[ri][ci] = value

    return compacted + rest


def _bsd_excel_is_stop_row(row_values: List[str]) -> bool:
    """Nur BSD-Tabelle: Einlage/Kantholz-Zeilen nicht mit anderen Zeilen mischen."""
    for v in row_values:
        txt = str(v or '').strip().lower()
        if txt.startswith(('einlage', 'kantholz')):
            return True
    return False


def _bsd_excel_merge_safe_row_pairs(matrix_rows: List[List[str]]) -> List[List[str]]:
    """Nur BSD-Tabelle, minimaler Eingriff.

    Nebeneinanderliegende Zeilen werden nur dann zusammengezogen, wenn keine
    Spalte kollidiert. Einlage/Kantholz bleibt als eigene Zusatzzeile direkt
    beim zugehörigen Bundblock und wird nicht mit Bauteilen vermischt.
    """
    rows = [list(row) for row in matrix_rows]
    if not rows:
        return rows

    changed = True
    while changed:
        changed = False
        out: List[List[str]] = []
        i = 0
        while i < len(rows):
            current = list(rows[i])
            if i + 1 < len(rows):
                nxt = list(rows[i + 1])
                if not _bsd_excel_is_stop_row(current) and not _bsd_excel_is_stop_row(nxt):
                    max_len = min(len(current), len(nxt))
                    conflict = any(str(current[c] or '').strip() and str(nxt[c] or '').strip() for c in range(max_len))
                    if not conflict:
                        merged = [str(current[c] or '').strip() or str(nxt[c] or '').strip() for c in range(len(current))]
                        out.append(merged)
                        i += 2
                        changed = True
                        continue
            out.append(current)
            i += 1
        rows = out

    return rows


def _bsd_display_matrix_rows(matrix_df: pd.DataFrame) -> Tuple[List[str], List[List[str]]]:
    """Einheitliche BSD-Tabellenzeilen für Excel/TXT/PDF.

    V84:
    Der zusätzliche Bundblock-Verdichter aus v74/v75 wird NICHT mehr pauschal
    auf alle Pritschen angewendet. Er war für F02 Anhänger / B71-B73 nötig,
    hat bei F01 LKW aber den Bund Mitte links optisch nach oben gezogen.

    Minimaler Eingriff:
    - Standard bleibt wie v73: Einlage bleibt beim Bund, Einzelteile kompakter.
    - Der spezielle obere-Bund-Verdichter läuft nur noch, wenn die bekannte
      F02-Anhänger-Konstellation B71/B72/B73 vorhanden ist.
    - Keine Änderung an Verladung / Geometrie / Packlogik.
    """
    position_cols, raw_rows = _bsd_text_matrix_rows(matrix_df)
    rows = _bsd_excel_variant_b_rows(raw_rows)
    rows = _bsd_excel_pair_adjacent_bare_part_rows(rows)

    flat_labels = ' '.join(str(v or '') for row in rows for v in row)
    is_f02_anhaenger_top_bundle_case = all(token in flat_labels for token in ('B71:', 'B72:', 'B73:'))

    if is_f02_anhaenger_top_bundle_case:
        rows = _bsd_excel_compact_leading_bund_columns(rows)
        rows = _bsd_excel_merge_safe_row_pairs(rows)

    return position_cols, rows


def format_bsd_simple_text_matrix(matrix_df: pd.DataFrame) -> str:
    """Erzeugt die BSD als echte 6-Spalten-TXT-Matrix."""
    position_cols, matrix_rows = _bsd_display_matrix_rows(matrix_df)
    if not matrix_rows:
        return ''

    col_width = 18
    lines: List[str] = []
    header = ''.join(col.ljust(col_width) for col in position_cols)
    lines.append(header.rstrip())
    lines.append('-' * min(len(header.rstrip()), col_width * len(position_cols)))

    for vals in matrix_rows:
        line_parts: List[str] = []
        for value in vals:
            line_parts.append(str(value)[:col_width - 1].ljust(col_width))
        lines.append(''.join(line_parts).rstrip())

    lines.append('')
    lines.append('Hinweis: Einlage 40 / Lagenholz gemäss Einstellung zwischen den Bunden einlegen.')
    lines.append('BSD ist eine Darstellungs-Matrix. Mittige / breite Elemente werden zusammengefasst.')
    return '\n'.join(lines)


def _pdf_draw_bsd_matrix_page(c, page_w: float, page_h: float, margin: float, platform: pd.Series, matrix_df: pd.DataFrame, header: Dict[str, Any], project_name: str, logo_bytes: Optional[bytes] = None) -> None:
    """Zeichnet eine einfache BSD-Seite als Textmatrix.

    V84:
    - keine Boxen je Eintrag
    - keine Einlage als eigene sichtbare Box/Zeile
    - keine gemeinsamen waagerechten Linien
    - BSD bleibt Leseliste; Geometrie bleibt im Lageplan
    """
    from reportlab.lib import colors

    pname = str(platform.get('Pritsche', 'Pritsche'))
    _pdf_draw_logo(c, logo_bytes, page_w - margin - 95, page_h - 78, 85, 45)
    c.setFont('Helvetica-Bold', 16)
    c.drawString(margin, page_h - 36, f'Ladeplan BSD - {pname}')
    c.setFont('Helvetica', 9)
    c.drawString(margin, page_h - 54, f'Objekt / Datei: {header.get("Objekt_Name", project_name) or project_name}')
    c.drawString(margin, page_h - 70, f'Erstellt: {_now_europe_zurich().strftime("%d.%m.%Y")}')

    # Kopfbereich links/rechts.
    left_x = margin
    right_x = page_w / 2 + 20
    top_y = page_h - 100
    c.setStrokeColor(colors.black)
    c.rect(left_x, top_y - 125, page_w / 2 - margin - 35, 125, stroke=1, fill=0)
    c.rect(right_x, top_y - 125, page_w / 2 - margin - 20, 125, stroke=1, fill=0)

    c.setFont('Helvetica-Bold', 10)
    c.drawString(left_x + 8, top_y - 18, 'Pritsche:')
    c.drawString(right_x + 8, top_y - 18, 'Pritschen- / Frachtdaten')
    c.setFont('Helvetica', 8)
    left_lines = [
        f'Fuhre: {header.get("Fuhre_Nr", "")}',
        f'Fuhrenoption: {header.get("Fuhrenoption", "")}',
        f'Pritschenname: {header.get("Pritschenname", "")}',
        f'Sachbearbeiter: {header.get("Sachbearbeiter", "")}',
        f'Datum: {_now_europe_zurich().strftime("%d.%m.%Y")}',
    ]
    right_lines = [
        f'Pritschenhöhe: {safe_number(header.get("Pritschenhöhe_mm")):.0f} mm',
        f'Pritschenbreite: {safe_number(header.get("Pritschenbreite_mm")):.0f} mm',
        f'Frachthöhe: {safe_number(header.get("Frachthöhe_mm")):.0f} mm',
        f'Höhe gesamt: {safe_number(header.get("Höhe_gesamt_mm")):.0f} mm',
        f'Länge gesamt: {safe_number(header.get("Länge_gesamt_mm")):.0f} mm',
        f'Breite gesamt: {safe_number(header.get("Breite_gesamt_mm")):.0f} mm',
        f'Ladegewicht: {safe_number(header.get("Ladegewicht_kg")):.0f} kg',
        f'Eigengewicht Pritsche: {safe_number(header.get("Eigengewicht_Pritsche_kg")):.0f} kg',
        f'Gesamtgewicht: {safe_number(header.get("Gesamtgewicht_kg")):.0f} kg',
    ]
    for i, line in enumerate(left_lines):
        c.drawString(left_x + 8, top_y - 38 - i * 14, line)
    c.setFont('Helvetica', 7.2)
    for i, line in enumerate(right_lines):
        c.drawString(right_x + 8, top_y - 34 - i * 10.5, line)

    c.setFont('Helvetica', 6.4)
    c.drawString(left_x + 8, top_y - 110, 'Bezug: vorne = Fahrtrichtung; links/rechts = Blick von hinten nach vorne')
    c.drawString(left_x + 8, top_y - 120, 'Darstellung: BSD-Matrix. Mittige / breite Elemente werden zusammengefasst.')

    position_cols = _bsd_position_cols()
    rows = matrix_df.copy() if matrix_df is not None and not matrix_df.empty else pd.DataFrame()
    if rows.empty:
        c.setFont('Helvetica', 8)
        c.drawString(margin, top_y - 160, 'Keine Ladeplan-BSD-Daten vorhanden')
        return

    # Einheitliche BSD-Tabelle wie Excel:
    # Bundblock + zugehörige Einlage bleiben zusammen.
    position_cols, matrix_rows = _bsd_display_matrix_rows(rows)
    if not matrix_rows:
        c.setFont('Helvetica', 8)
        c.drawString(margin, top_y - 160, 'Keine sichtbaren BSD-Einträge vorhanden')
        return

    area_x = margin
    area_top = top_y - 155
    area_bottom = 42
    gap = 6
    col_w = (page_w - 2 * margin - gap * (len(position_cols) - 1)) / len(position_cols)
    header_h = 20
    usable_h = max(80, area_top - area_bottom - header_h - 8)
    row_h = min(15.0, max(7.5, usable_h / max(len(matrix_rows), 1)))
    font_size = 7.0 if row_h >= 10 else 5.8

    # Spaltenkopf. Keine Stapelkästen; nur einfache Textmatrix mit leichten Spaltentrennern.
    for ci, col in enumerate(position_cols):
        x0 = area_x + ci * (col_w + gap)
        c.setFillColor(colors.lightgrey)
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.45)
        c.rect(x0, area_top - header_h, col_w, header_h, stroke=1, fill=1)
        c.setFillColor(colors.black)
        c.setFont('Helvetica-Bold', 7.0)
        c.drawCentredString(x0 + col_w / 2.0, area_top - 13, col)
        c.setStrokeColor(colors.lightgrey)
        c.setLineWidth(0.25)
        c.line(x0, area_bottom, x0, area_top - header_h)
        c.line(x0 + col_w, area_bottom, x0 + col_w, area_top - header_h)

    def _draw_cell_text(x0: float, y0: float, w0: float, txt: str) -> None:
        txt = str(txt or '').strip()
        if not txt:
            return
        c.setFont('Helvetica', font_size)
        max_chars = max(8, int(w0 / (font_size * 0.52)))
        if len(txt) > max_chars:
            txt = txt[:max_chars - 1] + '…'
        c.drawString(x0 + 3, y0, txt)

    y = area_top - header_h - row_h + 3.5
    for vals in matrix_rows:
        if y < area_bottom:
            break
        for ci, value in enumerate(vals):
            x0 = area_x + ci * (col_w + gap)
            _draw_cell_text(x0, y, col_w - 6, value)
        y -= row_h

    c.setFillColor(colors.black)
    c.setFont('Helvetica', 6.4)
    c.drawString(margin, 24, bundle_spacer_pdf_note(platform.get('Einlage_zwischen_Lagen_mm')))
    c.drawString(margin, 14, 'BSD ist eine Darstellungs-Matrix. Mittige / breite Elemente werden nicht doppelt links/rechts geführt.')

def _pdf_draw_logo(c, logo_bytes: Optional[bytes], x: float, y: float, max_w: float = 90, max_h: float = 55) -> None:
    """Zeichnet optional ein Logo in die PDF-Seite."""
    if not logo_bytes:
        return
    try:
        from reportlab.lib.utils import ImageReader
        img = ImageReader(io.BytesIO(logo_bytes))
        iw, ih = img.getSize()
        if not iw or not ih:
            return
        scale = min(max_w / float(iw), max_h / float(ih))
        draw_w = iw * scale
        draw_h = ih * scale
        c.drawImage(img, x, y, width=draw_w, height=draw_h, preserveAspectRatio=True, mask='auto')
    except Exception:
        return

def _pdf_draw_bsd_reference_sketch(c, x: float, y: float, w: float = 180, h: float = 88, front_at_x_max: bool = True, left_at_y_max: bool = False) -> None:
    """Kleine Bezugs-Skizze: Welche Seite der Draufsicht gehört zu BSD VL/VR/HL/HR."""
    from reportlab.lib import colors
    c.saveState()
    c.setStrokeColor(colors.black)
    c.setFillColor(colors.white)
    c.setLineWidth(0.6)
    c.rect(x, y, w, h, stroke=1, fill=0)

    c.setFont('Helvetica-Bold', 6.7)
    c.setFillColor(colors.black)
    c.drawString(x + 5, y + h - 10, 'Bezug Draufsicht / BSD')

    pad_x = 34
    pad_y = 14
    bx = x + pad_x
    by = y + pad_y
    bw = w - pad_x * 2
    bh = h - pad_y - 25
    mid_x = bx + bw / 2
    mid_y = by + bh / 2

    c.setLineWidth(0.7)
    c.rect(bx, by, bw, bh, stroke=1, fill=0)
    c.setDash(2, 2)
    c.line(mid_x, by, mid_x, by + bh)
    c.line(bx, mid_y, bx + bw, mid_y)
    c.setDash()

    # Aktuelle feste Darstellung: X läuft horizontal, Y vertikal.
    left_end = 'Hinten' if front_at_x_max else 'Vorne'
    right_end = 'Vorne' if front_at_x_max else 'Hinten'
    top_side = 'Links' if left_at_y_max else 'Rechts'
    bottom_side = 'Rechts' if left_at_y_max else 'Links'

    c.setFont('Helvetica', 5.8)
    c.drawRightString(bx - 3, mid_y - 2, left_end)
    c.drawString(bx + bw + 3, mid_y - 2, right_end)
    c.drawCentredString(mid_x, by + bh + 3, top_side)
    c.drawCentredString(mid_x, by - 8, bottom_side)

    c.setFont('Helvetica', 4.9)
    c.drawString(x + 5, y + h - 17, 'Blick: von hinten nach vorne')

    c.setFont('Helvetica-Bold', 6.0)
    c.drawCentredString((bx + mid_x) / 2, (mid_y + by + bh) / 2 - 2, 'HL' if left_end == 'Hinten' and top_side == 'Links' else 'HR')
    c.drawCentredString((mid_x + bx + bw) / 2, (mid_y + by + bh) / 2 - 2, 'VL' if right_end == 'Vorne' and top_side == 'Links' else 'VR')
    c.drawCentredString((bx + mid_x) / 2, (by + mid_y) / 2 - 2, 'HL' if left_end == 'Hinten' and bottom_side == 'Links' else 'HR')
    c.drawCentredString((mid_x + bx + bw) / 2, (by + mid_y) / 2 - 2, 'VL' if right_end == 'Vorne' and bottom_side == 'Links' else 'VR')

    c.setFont('Helvetica', 4.8)
    c.drawString(x + 5, y + 11, 'Vorne = Fahrtrichtung / Zugfahrzeug')
    c.drawString(x + 5, y + 5, 'Links / Rechts = von hinten nach vorne geschaut')
    c.restoreState()


def _pdf_layer_table_data_for_platform(placements_df: pd.DataFrame, platform: pd.Series, bundle_overview_only: bool = False) -> List[Tuple[str, str]]:
    """Erzeugt kompakte Lagentabelle von unten nach oben.

    - Kantholz / Einlage / Bundeinlage / Lagenholz / Unterbau zählen nicht als Lage.
    - Gruppierung nach Z-Unterkante.
    - Eine Lage kann mehrere Bauteile enthalten; diese werden in einer Zeile zusammengefasst.
    """
    if placements_df is None or placements_df.empty:
        return []
    pname = str(platform.get('Pritsche', ''))
    rows = placements_df[placements_df['Pritsche'].astype(str) == pname].copy()
    if rows.empty:
        return []
    typ = rows.get('Typ', pd.Series(dtype=str)).astype(str).str.strip()
    skip = ['Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz', 'Unterbau']
    rows = rows[~typ.isin(skip)].copy()
    if rows.empty:
        return []
    rows['Z_mm'] = pd.to_numeric(rows.get('Z_mm'), errors='coerce').fillna(0.0)
    rows = rows.sort_values(['Z_mm', 'X_mm', 'Y_mm'], kind='stable')

    layer_map: Dict[float, List[str]] = {}
    for _, row in rows.iterrows():
        z = round(safe_number(row.get('Z_mm')), 3)
        labels = _pdf_label_lines(row, 'side_left', bundle_overview_only=bundle_overview_only)
        labels = [str(v).replace('<br>', ' ').strip() for v in labels if str(v).strip()]
        if not labels:
            labels = [_format_bsd_cell(row)]
        layer_map.setdefault(z, [])
        for label in labels:
            if label not in layer_map[z]:
                layer_map[z].append(label)

    data: List[Tuple[str, str]] = []
    for idx, z in enumerate(sorted(layer_map.keys()), start=1):
        joined = ' / '.join(layer_map[z])
        data.append((f'L{idx}', joined))
    return data


def _pdf_draw_layer_table(c, x: float, y: float, w: float, h: float, layer_rows: List[Tuple[str, str]], title: str = 'Lagentabelle (unten nach oben)') -> None:
    """Zeichnet kleine Lagentabelle als Legende neben den Ansichten."""
    from reportlab.lib import colors
    c.saveState()
    c.setStrokeColor(colors.black)
    c.setFillColor(colors.white)
    c.rect(x, y, w, h, stroke=1, fill=1)
    c.setFont('Helvetica-Bold', 8.5)
    c.drawString(x + 5, y + h - 12, title)
    c.setFont('Helvetica-Bold', 7.5)
    c.drawString(x + 6, y + h - 26, 'Lage')
    c.drawString(x + 34, y + h - 26, 'Bauteile')
    c.line(x + 4, y + h - 30, x + w - 4, y + h - 30)

    if not layer_rows:
        c.setFont('Helvetica', 7)
        c.drawString(x + 6, y + h - 44, 'Keine Lagen vorhanden')
        c.restoreState()
        return

    available_h = max(20, h - 38)
    max_rows = max(1, int(available_h // 11))
    display_rows = layer_rows[:max_rows]
    row_h = min(11.0, available_h / max(1, len(display_rows)))
    yy = y + h - 41
    for i, (layer, text_value) in enumerate(display_rows):
        if i > 0:
            c.setStrokeColor(colors.HexColor('#d0d0d0'))
            c.line(x + 4, yy + 2, x + w - 4, yy + 2)
            c.setStrokeColor(colors.black)
        c.setFont('Helvetica-Bold', 7.4)
        c.drawString(x + 6, yy - 4, layer)
        c.setFont('Helvetica', 7.0)
        txt = _pdf_truncate_to_width(c, text_value, w - 40, 'Helvetica', 7.0)
        c.drawString(x + 34, yy - 4, txt)
        yy -= row_h
    c.restoreState()


def create_loading_pdf(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    warnings_df: pd.DataFrame,
    project_name: str = 'BVX Verladeplanung',
    project_meta: Optional[Dict[str, Any]] = None,
    logo_bytes: Optional[bytes] = None,
) -> bytes:
    """Erstellt einen einfachen A3-Pritschenplan als PDF pro Pritsche."""
    try:
        from reportlab.lib.pagesizes import A3, landscape
        from reportlab.pdfgen import canvas
        from reportlab.lib import colors
    except ImportError as exc:
        raise RuntimeError('Für den PDF-Export muss reportlab installiert sein: pip install reportlab') from exc

    project_meta = project_meta or {}
    front_at_x_max, left_at_y_max = _orientation_flags_from_meta(project_meta)
    # V100 PDF-Bezug: vorne = Fahrtrichtung; links/rechts = von hinten nach vorne geschaut.
    pdf_front_at_x_max = True
    pdf_left_at_y_max = True
    bundle_overview_only = _project_meta_bool(project_meta, 'Bundnummern_nur_in_Verladung', False)
    output = io.BytesIO()
    c = canvas.Canvas(output, pagesize=landscape(A3))
    page_w, page_h = landscape(A3)
    margin = 24

    if platforms_df is None or platforms_df.empty:
        c.drawString(margin, page_h - margin, 'Keine Pritschen vorhanden')
        c.save()
        return output.getvalue()

    # V116: ein gemeinsamer PDF-Massstab pro Export. Dadurch werden Fuhren
    # nicht mehr je Seite unterschiedlich stark aufgeblasen.
    pdf_scale_context = _pdf_build_scale_context(placements_df, platforms_df)

    for _, platform in platforms_df.iterrows():
        pname = str(platform.get('Pritsche', 'Pritsche'))
        srow = summary_df[summary_df['Pritsche'].astype(str) == pname]
        srow = srow.iloc[0] if not srow.empty else pd.Series(dtype=object)

        _pdf_draw_logo(c, logo_bytes, page_w - 120, page_h - 70, 90, 50)
        c.setFont('Helvetica-Bold', 16)
        c.drawString(margin, page_h - 36, f'Pritschenplan - {pname}')
        c.setFont('Helvetica', 9)
        c.drawString(margin, page_h - 54, f'Objekt / Datei: {project_meta.get("Objekt_Name", project_name) or project_name}')
        c.drawString(margin, page_h - 70, f'Erstellt: {_now_europe_zurich().strftime("%d.%m.%Y")}')
        sachbearbeiter = str(project_meta.get('Sachbearbeiter', '') or '').strip()
        if sachbearbeiter:
            c.drawString(margin, page_h - 86, f'Sachbearbeiter: {sachbearbeiter}')

        info_x = page_w - 245
        info_y = page_h - 40
        c.setFont('Helvetica-Bold', 10)
        c.drawString(info_x, info_y, 'Info Pritsche')
        c.setFont('Helvetica', 8)
        load_vals = _load_dimension_values_for_platform(placements_df, platform, srow)
        info_lines = [
            f'Transport: {project_meta.get("Transport_Name", platform.get("Fuhrenoption", ""))}',
            f'Fuhrenoption: {platform.get("Fuhrenoption", "")}',
            f'Länge Ladung: {load_vals["Länge_Ladung_mm"]:.0f} mm',
            f'Breite Ladung: {load_vals["Breite_Ladung_mm"]:.0f} mm',
            f'Höhe Ladung: {load_vals["Höhe_Ladung_mm"]:.0f} mm',
            f'Ladegewicht: {load_vals["Ladegewicht_kg"]:.0f} kg',
            f'Eigengewicht: {load_vals["Eigengewicht_kg"]:.0f} kg',
            f'Gesamtgewicht: {load_vals["Gesamtgewicht_kg"]:.0f} kg',
        ]
        for i, line in enumerate(info_lines):
            c.drawString(info_x, info_y - 16 - i * 13, line)

        hint_x = margin
        hint_y = page_h - 105
        c.setFont('Helvetica-Bold', 9)
        c.drawString(hint_x, hint_y, 'Infos zur Verladung')
        c.setFont('Helvetica', 8)
        hints = [
            '- Unterleghölzer gemäss Einstellung einlegen',
            '- Bunde / Bauteile gemäss Plan laden',
            '- Sichtseite / Schutz gemäss Projektvorgabe beachten',
            '- Ladung sichern und Verladereihenfolge prüfen',
        ]
        for i, line in enumerate(hints):
            c.drawString(hint_x, hint_y - 14 - i * 12, line)

        # Schwerpunktangaben und QS-Freigabe zusammen in einem eigenen Rahmen.
        # Dieser steht zwischen den Verladehinweisen und dem Bezug zur BSD-
        # Draufsicht und überdeckt nicht mehr das rechte Infofeld.
        quality_x = margin + 320
        quality_y = page_h - 176
        quality_w = 220
        quality_h = 88
        c.setStrokeColor(colors.black)
        c.rect(quality_x, quality_y, quality_w, quality_h, stroke=1, fill=0)
        c.setFont('Helvetica-Bold', 8)
        c.drawString(quality_x + 8, quality_y + quality_h - 14, 'Qualitätssicherung')
        c.setFont('Helvetica', 7.2)
        c.drawString(
            quality_x + 8,
            quality_y + quality_h - 29,
            f'SP ab vorne: {load_vals.get("Schwerpunkt_X_ab_Vorne_mm", 0.0):.0f} mm',
        )
        c.drawString(
            quality_x + 8,
            quality_y + quality_h - 42,
            f'Mitte P: {load_vals.get("Pritschenmitte_ab_Vorne_mm", 0.0):.0f} mm',
        )
        c.drawString(
            quality_x + 8,
            quality_y + quality_h - 55,
            _format_sp_deviation_from_front(load_vals.get("Schwerpunkt_Abstand_ab_Vorne_mm", 0.0)),
        )
        c.drawString(quality_x + 8, quality_y + 14, 'Datum: ______________')
        c.drawString(quality_x + 118, quality_y + 14, 'Visum: _________')

        # V106: finale Ausgabe-/Darstellungs-Korrektur ohne Verladelogik.
        _pdf_draw_bsd_reference_sketch(c, margin + 545, page_h - 176, 230, 88, front_at_x_max=pdf_front_at_x_max, left_at_y_max=pdf_left_at_y_max)

        # V116: Seitenansicht und Stirnansicht sind in der Höhe gekoppelt.
        # Ober-/Unterkante der oberen und unteren Ansichten laufen jeweils in einer Linie.
        # Die Stirnansicht nutzt echte Sichtlogik: nur sichtbare hintere Restflächen werden schraffiert.
        _pdf_draw_view(c, placements_df, platform, margin, 430, 745, 205, 'side_left', 'Linke Seitenansicht', front_at_x_max=pdf_front_at_x_max, left_at_y_max=pdf_left_at_y_max, bundle_overview_only=bundle_overview_only, show_dimensions=True, scale_context=pdf_scale_context)
        _pdf_draw_view(c, placements_df, platform, margin, 125, 745, 205, 'side_right', 'Rechte Seitenansicht', front_at_x_max=pdf_front_at_x_max, left_at_y_max=pdf_left_at_y_max, bundle_overview_only=bundle_overview_only, show_dimensions=True, scale_context=pdf_scale_context)
        _pdf_draw_view(c, placements_df, platform, margin + 780, 430, 220, 205, 'back', 'Stirnansicht hinten', front_at_x_max=pdf_front_at_x_max, left_at_y_max=pdf_left_at_y_max, bundle_overview_only=bundle_overview_only, show_dimensions=False, scale_context=pdf_scale_context)
        _pdf_draw_view(c, placements_df, platform, margin + 780, 125, 220, 205, 'front', 'Stirnansicht vorne', front_at_x_max=pdf_front_at_x_max, left_at_y_max=pdf_left_at_y_max, bundle_overview_only=bundle_overview_only, show_dimensions=False, scale_context=pdf_scale_context)
        _pdf_draw_view(c, placements_df, platform, margin + 1025, 165, 140, 435, 'top_rotated', 'Draufsicht', front_at_x_max=pdf_front_at_x_max, left_at_y_max=pdf_left_at_y_max, bundle_overview_only=bundle_overview_only, show_dimensions=True, scale_context=pdf_scale_context)

        if not bundle_overview_only and (placements_df.get('Typ', pd.Series(dtype=str)) == 'Bund').any():
            c.setFont('Helvetica', 7)
            c.setFillColor(colors.black)
            c.drawString(margin, 24, 'Darstellung: Einzelteile im Bund am Bundursprung bündig; individuelle Innenversätze sind nicht hinterlegt.')
        required_transverse = placements_df[
            placements_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(platform.get('Pritsche')))
            & placements_df.get('Einheit_ID', pd.Series(dtype=str)).astype(str).str.startswith('UBY_')
        ]
        if not required_transverse.empty:
            c.setFont('Helvetica-Bold', 7)
            c.setFillColor(colors.black)
            c.drawString(margin, 36,
                         f'Seitlicher Ausgleich erforderlich: {len(required_transverse)} eingezeichnete Auflager einsetzen. Zusätzliches Holzgewicht nicht enthalten.')
        c.showPage()

        # Zweite Seite: Ladeplan BSD Matrix je Pritsche, exakt gleicher Bezug wie PDF-Ansichten.
        matrix = create_bsd_matrix_for_platform(placements_df, platform, front_at_x_max=pdf_front_at_x_max, left_at_y_max=pdf_left_at_y_max, bundle_overview_only=bundle_overview_only)
        if not matrix.empty:
            header = create_bsd_header_for_platform(platform, summary_df, warnings_df, project_meta, placements_df)
            _pdf_draw_bsd_matrix_page(c, page_w, page_h, margin, platform, matrix, header, project_meta.get('Objekt_Name', project_name) or project_name, logo_bytes=logo_bytes)
            c.showPage()

    c.save()
    return output.getvalue()


# =============================================================================
# Streamlit Bereiche
# =============================================================================

def render_analysis_module(uploaded_file) -> None:
    if uploaded_file is None:
        st.info('Bitte laden Sie eine BVX-Datei in der Seitenleiste hoch.')
        col1, col2 = st.columns(2)
        with col1:
            st.markdown('''
            ### Unterstützte Formate
            - XML Format BVX
            - Text Format BVX
            ''')
        with col2:
            st.markdown('''
            ### Erkannte Operationen
            - Bohrungen
            - Fräsungen
            - Sägeschnitte
            - weitere Operationen
            ''')
        return

    content = read_uploaded_text(uploaded_file)
    parser = BVXParser()
    result = parser.parse(content, uploaded_file.name)

    st.header('Übersicht')
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(label='Bauteile', value=result.part_count)
    col2.metric(label='Operationstypen', value=result.operation_count, delta=f'{result.total_operation_count} gesamt')
    col3.metric(label='Bauteilvolumen', value=format_volume(result.total_volume))
    col4.metric(label='Bearbeitetes Volumen', value=format_volume(result.machined_volume))

    if result.part_dimensions:
        st.subheader('Bauteilabmessungen erstes Bauteil')
        dims = result.part_dimensions
        col1, col2, col3 = st.columns(3)
        col1.info(f"**Länge:** {dims['length']:.1f} mm")
        col2.info(f"**Breite:** {dims['width']:.1f} mm")
        col3.info(f"**Höhe:** {dims['height']:.1f} mm")

    tab1, tab2, tab3, tab4, tab5 = st.tabs(['Bauteile', 'Operationstabelle', 'Diagramme', 'Positionsübersicht', 'Excel Export'])

    with tab1:
        st.subheader('Bauteilliste')
        parts_df = parts_to_dataframe(result.parts, density_kg_m3=500)
        st.dataframe(parts_df, use_container_width=True, hide_index=True)

    with tab2:
        st.subheader('Bearbeitungen Details')
        col1, col2 = st.columns([1, 2])
        with col1:
            operation_types = sorted(set(op.op_type for op in result.operations))
            selected_type = st.selectbox('Nach Typ filtern', ['Alle'] + operation_types, key='filter_type')
        with col2:
            search_term = st.text_input('Suchen...', key='search', placeholder='Typ, Durchmesser oder Tiefe')

        filtered_ops = result.operations
        if selected_type != 'Alle':
            filtered_ops = [op for op in filtered_ops if op.op_type == selected_type]
        if search_term:
            search_lower = search_term.lower()
            filtered_ops = [op for op in filtered_ops if
                            search_lower in op.op_type.lower() or
                            (op.diameter and search_lower in str(op.diameter)) or
                            (op.depth and search_lower in str(op.depth))]

        df_data = []
        for op in filtered_ops:
            df_data.append({
                'Typ': op.op_type,
                'Anzahl': op.count,
                'Durchmesser (mm)': f'{op.diameter:.1f}' if op.diameter else '-',
                'Länge/Tiefe (mm)': f'{op.depth:.1f}' if op.depth else '-',
                'Volumen': format_volume(op.volume),
            })
        df = pd.DataFrame(df_data)
        if not df.empty:
            st.dataframe(df, use_container_width=True, hide_index=True)
            total_ops = sum(op.count for op in filtered_ops)
            st.caption(f'Zeigt {len(filtered_ops)} Operationstypen ({total_ops} Operationen gesamt)')
        else:
            st.warning('Keine Operationen gefunden.')

    with tab3:
        st.subheader('Visualisierungen')
        col1, col2 = st.columns(2)
        with col1:
            type_counts = Counter(op.op_type for op in result.operations for _ in range(op.count))
            if type_counts:
                fig_pie = px.pie(values=list(type_counts.values()), names=list(type_counts.keys()), title='Operationen nach Typ', hole=0.4)
                st.plotly_chart(fig_pie, use_container_width=True)
        with col2:
            volume_by_type: Dict[str, float] = {}
            for op in result.operations:
                volume_by_type[op.op_type] = volume_by_type.get(op.op_type, 0) + op.volume
            if volume_by_type:
                fig_bar = px.bar(
                    x=list(volume_by_type.keys()),
                    y=[v * 1_000_000 for v in volume_by_type.values()],
                    title='Volumen nach Operationstyp (mm³)',
                    labels={'x': 'Operationstyp', 'y': 'Volumen (mm³)'},
                )
                st.plotly_chart(fig_bar, use_container_width=True)

        diameters = [op.diameter for op in result.operations if op.diameter and op.diameter > 0]
        if diameters:
            fig_hist = px.histogram(x=diameters, nbins=20, title='Verteilung der Durchmesser', labels={'x': 'Durchmesser (mm)', 'y': 'Anzahl'})
            st.plotly_chart(fig_hist, use_container_width=True)

    with tab4:
        st.subheader('2D Positionsübersicht')
        ops_with_pos = [op for op in result.operations if op.x is not None and op.y is not None]
        if ops_with_pos:
            fig_scatter = go.Figure()
            for op_type in set(op.op_type for op in ops_with_pos):
                type_ops = [op for op in ops_with_pos if op.op_type == op_type]
                fig_scatter.add_trace(go.Scatter(
                    x=[op.x for op in type_ops],
                    y=[op.y for op in type_ops],
                    mode='markers',
                    name=op_type,
                    marker=dict(size=10),
                    text=[f'{op.op_type}<br>D: {op.diameter or "-"} mm' for op in type_ops],
                    hovertemplate='<b>%{text}</b><br>X: %{x}<br>Y: %{y}<extra></extra>'
                ))
            if result.part_dimensions:
                dims = result.part_dimensions
                fig_scatter.add_shape(type='rect', x0=0, y0=0, x1=dims['length'], y1=dims['width'], line=dict(dash='dash'))
            fig_scatter.update_layout(title='Operationspositionen auf Bauteil', xaxis_title='X Position (mm)', yaxis_title='Y Position (mm)', showlegend=True, height=500)
            st.plotly_chart(fig_scatter, use_container_width=True)
        else:
            st.info('Keine Positionsdaten in der BVX-Datei vorhanden.')

    with tab5:
        st.subheader('Daten exportieren')
        df_export = pd.DataFrame([{
            'Typ': op.op_type,
            'Anzahl': op.count,
            'Durchmesser_mm': op.diameter,
            'Tiefe_mm': op.depth,
            'Laenge_mm': op.length,
            'Volumen_m3': op.volume,
            'X': op.x,
            'Y': op.y,
            'Z': op.z,
        } for op in result.operations])
        parts_df = parts_to_dataframe(result.parts, density_kg_m3=500)

        col1, col2 = st.columns(2)
        with col1:
            csv = df_export.to_csv(index=False)
            st.download_button(
                label='CSV herunterladen',
                data=csv,
                file_name=f"{result.file_name.replace('.bvx', '').replace('.BVX', '')}_analyse.csv",
                mime='text/csv',
            )
        with col2:
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                parts_df.to_excel(writer, sheet_name='Bauteile', index=False)
                df_export.to_excel(writer, sheet_name='Operationen', index=False)
                summary_data = {
                    'Eigenschaft': ['Dateiname', 'Anzahl Bauteile', 'Anzahl Operationstypen', 'Gesamtoperationen', 'Bauteilvolumen (m³)', 'Bearbeitetes Volumen (m³)'],
                    'Wert': [result.file_name, result.part_count, result.operation_count, result.total_operation_count, result.total_volume, result.machined_volume]
                }
                pd.DataFrame(summary_data).to_excel(writer, sheet_name='Zusammenfassung', index=False)
            st.download_button(
                label='Excel herunterladen',
                data=output.getvalue(),
                file_name=f"{result.file_name.replace('.bvx', '').replace('.BVX', '')}_analyse.xlsx",
                mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            )


def _control_extract_numbers(value: Any) -> List[int]:
    """Extrahiert numerische Bauteilnummern für Kontrolltabellen."""
    text = str(value or '')
    nums: List[int] = []
    for m in re.findall(r'\d+', text):
        try:
            nums.append(int(m))
        except Exception:
            pass
    return nums


def _control_nums_from_row(row: pd.Series) -> List[int]:
    labels = _split_bsd_text_list(row.get('Bauteile_Liste', ''), row.get('Bauteile', row.get('Ansicht_Liste', '')))
    nums: List[int] = []
    for label in labels:
        nums.extend(_control_extract_numbers(label))
    if not nums:
        nums = _control_extract_numbers(row.get('Ansicht_Label', row.get('Bauteile', '')))
    return nums


def _control_join_nums(nums: List[int], max_items: int = 12) -> str:
    if not nums:
        return ''
    if len(nums) <= max_items:
        return ' / '.join(str(n) for n in nums)
    return ' / '.join(str(n) for n in nums[:max_items]) + ' / ...'


def _control_platform_order(platforms_df: pd.DataFrame) -> Dict[str, int]:
    order: Dict[str, int] = {}
    if platforms_df is None or platforms_df.empty or 'Pritsche' not in platforms_df.columns:
        return order
    for idx, (_, row) in enumerate(platforms_df.reset_index(drop=True).iterrows(), start=1):
        order[str(row.get('Pritsche', ''))] = idx
    return order


def build_control_bundle_table(units_df: pd.DataFrame) -> pd.DataFrame:
    """Kontrolltabelle: Welche Bauteile stecken in welchem Bund/Verladeeinheit?"""
    if units_df is None or units_df.empty:
        return pd.DataFrame()
    rows: List[Dict[str, Any]] = []
    for idx, row in units_df.reset_index(drop=True).iterrows():
        nums = _control_nums_from_row(row)
        is_ascending = nums == sorted(nums) if nums else True
        rows.append({
            'Reihenfolge': idx + 1,
            'Einheit_ID': row.get('Einheit_ID', ''),
            'Typ': row.get('Typ', ''),
            'Anzahl_Bauteile': int(safe_number(row.get('Anzahl_Bauteile'), 0)),
            'Bauteile_im_Bund': _control_join_nums(nums),
            'Nummer_min': min(nums) if nums else '',
            'Nummer_max': max(nums) if nums else '',
            'Bund_intern_aufsteigend': 'OK' if is_ascending else 'prüfen',
            'Länge_mm': safe_number(row.get('Länge_mm')),
            'Breite_mm': safe_number(row.get('Breite_mm')),
            'Höhe_mm': safe_number(row.get('Höhe_mm')),
            'Gewicht_kg': safe_number(row.get('Gewicht_kg')),
            'Warnung': row.get('Warnung', ''),
        })
    return pd.DataFrame(rows)


def build_control_assignment_table(placements_df: pd.DataFrame, platforms_df: pd.DataFrame) -> pd.DataFrame:
    """Kontrolltabelle: Welche fortlaufenden Nummernbereiche landen auf welcher Pritsche?"""
    if placements_df is None or placements_df.empty:
        return pd.DataFrame()
    porder = _control_platform_order(platforms_df)
    known_nums = {
        num
        for _, row in placements_df.iterrows()
        for num in _control_nums_from_row(row)
    }
    loaded = placements_df[placements_df.get('Pritsche', '').astype(str) != 'NICHT VERLADEN'].copy()
    if loaded.empty:
        return pd.DataFrame()
    rows: List[Dict[str, Any]] = []
    last_max: Optional[int] = None
    for pname in sorted(loaded['Pritsche'].astype(str).unique(), key=lambda p: porder.get(p, 999999)):
        group = loaded[loaded['Pritsche'].astype(str) == pname]
        nums: List[int] = []
        for _, r in group.iterrows():
            nums.extend(_control_nums_from_row(r))
        nums_unique = sorted(set(nums))
        min_num = min(nums_unique) if nums_unique else None
        max_num = max(nums_unique) if nums_unique else None
        ruecksprung = bool(last_max is not None and min_num is not None and min_num <= last_max)
        missing_inside = ''
        if min_num is not None and max_num is not None:
            # Projektnummern müssen nicht lückenlos vergeben sein. Als fehlend
            # gelten deshalb nur Nummern, die in der Eingabe tatsächlich
            # vorkommen, aber nicht auf dieser Pritsche liegen.
            expected = {
                num for num in known_nums
                if min_num <= num <= max_num
            }
            missing = sorted(expected.difference(set(nums_unique)))
            if missing:
                missing_inside = _control_join_nums(missing, 20)
        rows.append({
            'Pritschen_Reihenfolge': porder.get(pname, 999999),
            'Pritsche': pname,
            'Fuhre_Nr': int(safe_number(group['Fuhre_Nr'].iloc[0], 0)) if 'Fuhre_Nr' in group.columns else '',
            'Einheiten': int(group['Einheit_ID'].nunique()) if 'Einheit_ID' in group.columns else len(group),
            'Bauteilnummer_von': min_num if min_num is not None else '',
            'Bauteilnummer_bis': max_num if max_num is not None else '',
            'Rücksprung_zur_vorigen_Pritsche': 'prüfen' if ruecksprung else 'OK',
            'Fehlende_Nummern_innerhalb_Bereich': missing_inside,
            'Ladegewicht_kg': round(float(pd.to_numeric(group.get('Gewicht_kg'), errors='coerce').fillna(0).sum()), 1),
        })
        if max_num is not None:
            last_max = max(last_max or max_num, max_num)
    return pd.DataFrame(rows)


def build_control_layer_table(placements_df: pd.DataFrame, platforms_df: pd.DataFrame) -> pd.DataFrame:
    """Kontrolltabelle: Lage, Position und Reihenfolge je Pritsche."""
    if placements_df is None or placements_df.empty:
        return pd.DataFrame()
    porder = _control_platform_order(platforms_df)
    platform_lookup = {}
    if platforms_df is not None and not platforms_df.empty:
        for _, p in platforms_df.iterrows():
            platform_lookup[str(p.get('Pritsche', ''))] = p
    rows: List[Dict[str, Any]] = []
    loaded = placements_df[placements_df.get('Pritsche', '').astype(str) != 'NICHT VERLADEN'].copy()
    for pname in sorted(loaded['Pritsche'].astype(str).unique(), key=lambda p: porder.get(p, 999999)):
        group = loaded[loaded['Pritsche'].astype(str) == pname].copy()
        if group.empty:
            continue
        group['Z_mm'] = pd.to_numeric(group.get('Z_mm'), errors='coerce').fillna(0.0)
        unique_z_bottom = sorted(group['Z_mm'].unique())
        bottom_rank = {z: i + 1 for i, z in enumerate(unique_z_bottom)}
        top_rank = {z: len(unique_z_bottom) - i for i, z in enumerate(unique_z_bottom)}
        platform = platform_lookup.get(pname)
        p_width = safe_number(platform.get('Breite_mm')) if platform is not None else safe_number(group.get('Breite_mm', pd.Series([0])).max())
        p_center_y = p_width / 2 if p_width else 0.0
        sort_cols = ['Z_mm', 'Y_mm', 'X_mm']
        group = group.sort_values([c for c in sort_cols if c in group.columns], ascending=[False, True, True][:len([c for c in sort_cols if c in group.columns])], kind='stable')
        for _, r in group.iterrows():
            nums = _control_nums_from_row(r)
            y = safe_number(r.get('Y_mm'))
            w = safe_number(r.get('Breite_mm'))
            y_center = y + w / 2
            if p_width and w >= p_width * 0.82:
                y_pos = 'volle Breite / mittig'
            elif p_width and y_center < p_center_y:
                y_pos = 'links'
            elif p_width:
                y_pos = 'rechts'
            else:
                y_pos = ''
            z = safe_number(r.get('Z_mm'))
            rows.append({
                'Pritschen_Reihenfolge': porder.get(pname, 999999),
                'Pritsche': pname,
                'Lage_von_oben': top_rank.get(z, ''),
                'Lage_von_unten': bottom_rank.get(z, ''),
                'Z_mm': z,
                'Einheit_ID': r.get('Einheit_ID', ''),
                'Typ': r.get('Typ', ''),
                'Bauteile': _control_join_nums(nums),
                'Nummer_min': min(nums) if nums else '',
                'Nummer_max': max(nums) if nums else '',
                'Y_Position': y_pos,
                'X_mm': safe_number(r.get('X_mm')),
                'Y_mm': y,
                'Länge_mm': safe_number(r.get('Länge_mm')),
                'Breite_mm': w,
                'Höhe_mm': safe_number(r.get('Höhe_mm')),
                'Gewicht_kg': safe_number(r.get('Gewicht_kg')),
            })
    return pd.DataFrame(rows)


def build_control_issue_table(bundle_control_df: pd.DataFrame, assignment_control_df: pd.DataFrame, layer_control_df: pd.DataFrame) -> pd.DataFrame:
    """Erzeugt eine kurze, fachliche Prüfliste vor dem PDF-Export."""
    issues: List[Dict[str, Any]] = []
    if bundle_control_df is not None and not bundle_control_df.empty and 'Bund_intern_aufsteigend' in bundle_control_df.columns:
        for _, r in bundle_control_df[bundle_control_df['Bund_intern_aufsteigend'] == 'prüfen'].iterrows():
            issues.append({'Bereich': 'Bundbildung', 'Pritsche': '', 'Schwere': 'mittel', 'Hinweis': f"Einheit {r.get('Einheit_ID')} ist intern nicht aufsteigend: {r.get('Bauteile_im_Bund')}"})
    if assignment_control_df is not None and not assignment_control_df.empty:
        for _, r in assignment_control_df[assignment_control_df['Rücksprung_zur_vorigen_Pritsche'] == 'prüfen'].iterrows():
            issues.append({'Bereich': 'Pritschen-Zuteilung', 'Pritsche': r.get('Pritsche', ''), 'Schwere': 'hoch', 'Hinweis': 'Bauteilnummern springen gegenüber der vorherigen Pritsche zurück.'})
        for _, r in assignment_control_df[assignment_control_df['Fehlende_Nummern_innerhalb_Bereich'].astype(str) != ''].iterrows():
            issues.append({'Bereich': 'Pritschen-Zuteilung', 'Pritsche': r.get('Pritsche', ''), 'Schwere': 'mittel', 'Hinweis': f"Nummernbereich ist nicht geschlossen. Fehlend: {r.get('Fehlende_Nummern_innerhalb_Bereich')}"})
    if layer_control_df is not None and not layer_control_df.empty:
        for pname, grp in layer_control_df.groupby('Pritsche'):
            g = grp.copy()
            g['Lage_von_oben_num'] = pd.to_numeric(g.get('Lage_von_oben'), errors='coerce')
            top = g[g['Lage_von_oben_num'] == 1]
            lower = g[g['Lage_von_oben_num'] > 1]
            top_nums = pd.to_numeric(top.get('Nummer_min'), errors='coerce').dropna()
            lower_nums = pd.to_numeric(lower.get('Nummer_min'), errors='coerce').dropna()
            if not top_nums.empty and not lower_nums.empty and float(top_nums.min()) > float(lower_nums.min()):
                issues.append({'Bereich': 'Lagenrichtung', 'Pritsche': pname, 'Schwere': 'hoch', 'Hinweis': 'Niedrigste Nummer liegt nicht oben. Stapelrichtung prüfen.'})
    return pd.DataFrame(issues)


def _pinned_manual_identity_labels(placements_df: Optional[pd.DataFrame]) -> List[str]:
    """Return logical part labels; generated physical support rows are excluded."""
    if placements_df is None or placements_df.empty:
        return []
    labels: List[str] = []
    for _, row in placements_df.iterrows():
        if not _is_real_load_type_value(row.get('Typ', '')):
            continue
        value = row.get('Bauteile_Liste', row.get('Bauteile', ''))
        labels.extend(_split_bsd_text_list(value, row.get('Bauteile', '')))
    return labels


def _pinned_manual_identity_signature(placements_df: Optional[pd.DataFrame]) -> Tuple[str, ...]:
    return tuple(sorted(str(value).strip() for value in _pinned_manual_identity_labels(placements_df)))


def _pinned_manual_preserve_nr_pl(
    placements_df: Optional[pd.DataFrame],
    source_parts_df: Optional[pd.DataFrame],
    pinned_unit_ids: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Carry imported Nr.PL values through replanning without decimal renumbering."""
    result = placements_df.copy() if placements_df is not None else pd.DataFrame()
    if result.empty or source_parts_df is None or source_parts_df.empty:
        return result
    if 'Bauteilnummer' not in source_parts_df.columns or 'Nr.PL' not in source_parts_df.columns:
        return result
    source_numbers: Dict[str, Any] = {}
    for _, row in source_parts_df.iterrows():
        label = str(row.get('Bauteilnummer', '')).strip()
        number = row.get('Nr.PL')
        if label and pd.notna(number):
            source_numbers[label] = number
    if 'Nr.PL' not in result.columns:
        result['Nr.PL'] = pd.NA
    else:
        result['Nr.PL'] = result['Nr.PL'].astype(object)
    for idx, row in result.iterrows():
        if not _is_real_load_type_value(row.get('Typ', '')):
            continue
        if (
            str(row.get('Einheit_ID', '')) in set(str(value) for value in (pinned_unit_ids or []))
            and pd.notna(row.get('Nr.PL'))
        ):
            continue
        labels = _split_bsd_text_list(
            row.get('Bauteile_Liste', row.get('Bauteile', '')),
            str(row.get('Bauteile', '')),
        )
        values = [source_numbers[label] for label in labels if label in source_numbers]
        if len(values) == 1:
            result.at[idx, 'Nr.PL'] = values[0]
        elif values:
            result.at[idx, 'Nr.PL'] = '|'.join(str(value) for value in values)
    return result


def _pinned_manual_namespace_replanned_ids(
    placements_df: Optional[pd.DataFrame],
    units_df: Optional[pd.DataFrame],
    pinned_placements_df: Optional[pd.DataFrame],
    trip_prefix: str,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Keep replanned IDs disjoint from pinned IDs and repair helper parent links."""
    placements = placements_df.copy() if placements_df is not None else pd.DataFrame()
    units = units_df.copy() if units_df is not None else pd.DataFrame()
    if placements.empty and units.empty:
        return placements, units
    pinned_ids = set()
    if pinned_placements_df is not None and not pinned_placements_df.empty:
        pinned_ids = set(pinned_placements_df.get('Einheit_ID', pd.Series(dtype=str)).dropna().astype(str))
    real_ids: List[str] = []
    for frame in (placements, units):
        if frame.empty or 'Einheit_ID' not in frame.columns:
            continue
        type_values = frame.get('Typ', pd.Series('', index=frame.index, dtype=str))
        for value in frame.loc[type_values.apply(_is_real_load_type_value), 'Einheit_ID'].dropna().astype(str):
            if value not in real_ids:
                real_ids.append(value)
    used = set(pinned_ids)
    id_map: Dict[str, str] = {}
    for old_id in real_ids:
        candidate = f'{trip_prefix}_{old_id}'
        while candidate in used:
            candidate = f'R_{candidate}'
        id_map[old_id] = candidate
        used.add(candidate)

    if not placements.empty and 'Einheit_ID' in placements.columns:
        for _, row in placements.iterrows():
            old_id = str(row.get('Einheit_ID', '') or '')
            if not old_id or old_id in id_map:
                continue
            typ = str(row.get('Typ', '') or '')
            parent = str(row.get('Auflager_fuer', '') or '')
            mapped_parent = id_map.get(parent, parent)
            candidate = ''
            if typ in {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}:
                for source_id in sorted(id_map, key=len, reverse=True):
                    mapped_id = id_map[source_id]
                    if old_id == f'UB_{source_id}':
                        candidate = f'UB_{mapped_id}'
                        break
                    if old_id.startswith(f'UBP_{source_id}_'):
                        candidate = f'UBP_{mapped_id}_{old_id[len(f"UBP_{source_id}_"):]}'
                        break
                    if old_id.startswith(f'UB_{source_id}_'):
                        candidate = f'UB_{mapped_id}_{old_id[len(f"UB_{source_id}_"):]}'
                        break
                if not candidate:
                    candidate = f'{trip_prefix}_{old_id}'
            else:
                candidate = f'{trip_prefix}_{old_id}'
            while candidate in used:
                candidate = f'R_{candidate}'
            id_map[old_id] = candidate
            used.add(candidate)

    for frame in (placements, units):
        if frame.empty:
            continue
        if 'Einheit_ID' in frame.columns:
            frame['Einheit_ID'] = frame['Einheit_ID'].map(
                lambda value: id_map.get(str(value), value) if pd.notna(value) else value
            )
        if 'Auflager_fuer' in frame.columns:
            frame['Auflager_fuer'] = frame['Auflager_fuer'].map(
                lambda value: id_map.get(str(value), value) if pd.notna(value) else value
            )
    return placements, units


def _pinned_manual_source_signature(
    placements_df: Optional[pd.DataFrame],
    platforms_df: Optional[pd.DataFrame],
    parts_df: Optional[pd.DataFrame] = None,
    options_df: Optional[pd.DataFrame] = None,
    pritschen_df: Optional[pd.DataFrame] = None,
    settings: Optional[Dict[str, Any]] = None,
) -> str:
    """Snapshot all inputs used by preview so an old preview cannot overwrite a new plan."""
    frames = [
        _loading_dataframe_signature(placements_df),
        _loading_dataframe_signature(platforms_df),
        _loading_dataframe_signature(parts_df),
        _loading_dataframe_signature(options_df),
        _loading_dataframe_signature(pritschen_df),
    ]
    settings_text = '|'.join(f'{key}={settings.get(key)!r}' for key in sorted(settings or {}))
    return '||'.join(frames + [settings_text])


def _pinned_manual_pair_support_rows(
    source_placements_df: pd.DataFrame,
    pair_rows: pd.DataFrame,
    coordinates: Dict[str, Dict[str, float]],
) -> pd.DataFrame:
    """Keep and translate associated support geometry as independent physical rows."""
    if source_placements_df is None or source_placements_df.empty or pair_rows.empty:
        return pd.DataFrame()
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    source_ids = set(pair_rows.get('Einheit_ID', pd.Series(dtype=str)).astype(str))
    chosen: List[pd.Series] = []
    for _, helper in source_placements_df.iterrows():
        if str(helper.get('Typ', '')).strip() not in helper_types:
            continue
        parent = str(helper.get('Auflager_fuer', '') or '')
        helper_id = str(helper.get('Einheit_ID', '') or '')
        linked = parent in source_ids or any(
            helper_id.endswith(f'_{unit_id}') or helper_id == f'UB_{unit_id}'
            for unit_id in source_ids
        )
        if not linked:
            continue
        parent_row = pair_rows[pair_rows['Einheit_ID'].astype(str).eq(parent)]
        if parent_row.empty:
            for unit_id in source_ids:
                if helper_id.endswith(f'_{unit_id}') or helper_id == f'UB_{unit_id}':
                    parent_row = pair_rows[pair_rows['Einheit_ID'].astype(str).eq(unit_id)]
                    break
        if parent_row.empty:
            continue
        parent_row = parent_row.iloc[0]
        unit_id = str(parent_row.get('Einheit_ID', ''))
        requested = coordinates[unit_id]
        old = source_placements_df[
            source_placements_df.get('Einheit_ID', pd.Series(dtype=str)).astype(str).eq(unit_id)
            & source_placements_df.get('Typ', pd.Series(dtype=str)).apply(_is_real_load_type_value)
        ]
        if old.empty:
            continue
        old = old.iloc[0]
        cloned = helper.copy()
        for axis in ('X_mm', 'Y_mm', 'Z_mm'):
            axis_name = axis[0]
            cloned[axis] = (
                safe_number(helper.get(axis))
                + safe_number(requested.get(f'{axis_name}_mm'))
                - safe_number(old.get(axis))
            )
        cloned['Pritsche'] = parent_row.get('Pritsche')
        cloned['Fuhre_Nr'] = parent_row.get('Fuhre_Nr')
        cloned['Fuhrenoption'] = parent_row.get('Fuhrenoption')
        cloned['Pritschenname'] = parent_row.get('Pritschenname')
        chosen.append(cloned)
    return pd.DataFrame(chosen).reset_index(drop=True) if chosen else pd.DataFrame()


def _pinned_manual_geometry_issues(
    placements_df: Optional[pd.DataFrame],
    platforms_df: Optional[pd.DataFrame],
) -> pd.DataFrame:
    """Reject malformed physical rows instead of letting NaN dimensions evade checks."""
    columns = ['Typ', 'Pritsche', 'Einheit_ID', 'Warnung', 'Details']
    if placements_df is None or placements_df.empty:
        return pd.DataFrame(columns=columns)
    rows = []
    physical_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    for _, row in placements_df.iterrows():
        pname = str(row.get('Pritsche', ''))
        if pname == 'NICHT VERLADEN':
            continue
        typ = str(row.get('Typ', '') or '')
        is_load = _is_real_load_type_value(typ)
        has_geometry = any(pd.notna(row.get(col)) for col in (
            'X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm'
        ))
        if not is_load and typ not in physical_types and not has_geometry:
            continue
        values = {col: safe_number(row.get(col), float('nan')) for col in (
            'X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm'
        )}
        if not all(math.isfinite(value) for value in values.values()) or any(
            values[col] <= 0 for col in ('Länge_mm', 'Breite_mm', 'Höhe_mm')
        ):
            rows.append({
                'Typ': 'Geometrie', 'Pritsche': pname,
                'Einheit_ID': str(row.get('Einheit_ID', '')),
                'Warnung': 'Physische Geometrie fehlt oder ist nicht endlich/gültig',
                'Details': ', '.join(f'{key}={row.get(key)}' for key in values),
            })
            continue
        platform_match = (
            platforms_df[platforms_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(pname)]
            if platforms_df is not None and not platforms_df.empty else pd.DataFrame()
        )
        if len(platform_match) != 1:
            rows.append({
                'Typ': 'Pritsche', 'Pritsche': pname,
                'Einheit_ID': str(row.get('Einheit_ID', '')),
                'Warnung': 'Physische Geometrie hat keine eindeutige Zielpritsche',
                'Details': '',
            })
            continue
        platform = platform_match.iloc[0]
        max_x = (
            safe_number(platform.get('Länge_mm'))
            + safe_number(platform.get('Überhang_vorne_mm'))
            + safe_number(platform.get('Überhang_hinten_mm'))
        )
        if (
            values['X_mm'] < -0.1
            or values['Y_mm'] < -0.1
            or values['Z_mm'] < -0.1
            or values['X_mm'] + values['Länge_mm'] > max_x + 0.1
            or values['Y_mm'] + values['Breite_mm'] > safe_number(platform.get('Breite_mm')) + 0.1
            or values['Z_mm'] + values['Höhe_mm'] > safe_number(platform.get('Max_Höhe_mm')) + 0.1
        ):
            rows.append({
                'Typ': 'Geometrie', 'Pritsche': pname,
                'Einheit_ID': str(row.get('Einheit_ID', '')),
                'Warnung': 'Physische Geometrie liegt ausserhalb der Pritschenlimits',
                'Details': '',
            })
    return pd.DataFrame(rows, columns=columns)


def _pinned_manual_physical_conflicts(
    placements_df: Optional[pd.DataFrame],
) -> pd.DataFrame:
    """Reject positive-volume intersections among loads and generated physical supports."""
    columns = ['Typ', 'Pritsche', 'Einheit_ID', 'Warnung', 'Details']
    if placements_df is None or placements_df.empty:
        return pd.DataFrame(columns=columns)
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    rows = placements_df[
        placements_df.get('Pritsche', pd.Series(dtype=str)).astype(str).ne('NICHT VERLADEN')
        & (
            placements_df.get('Typ', pd.Series(dtype=str)).apply(_is_real_load_type_value)
            | placements_df.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
        )
    ].copy()
    conflicts: List[Dict[str, Any]] = []
    for pname, group in rows.groupby(rows.get('Pritsche', pd.Series(dtype=str)).astype(str), sort=False):
        records = [(idx, row, _row_box_values(row)) for idx, row in group.iterrows()]
        records = [record for record in records if record[2] is not None]
        for pos, (idx_a, row_a, box_a) in enumerate(records):
            for idx_b, row_b, box_b in records[pos + 1:]:
                # Face/edge contact is valid support; only positive-volume penetration fails.
                penetrates = all(
                    _axis_overlap_mm(box_a[a0], box_a[a1], box_b[b0], box_b[b1], tol=0.0) > 0.0
                    for a0, a1, b0, b1 in (
                        (0, 1, 0, 1), (2, 3, 2, 3), (4, 5, 4, 5)
                    )
                )
                if not penetrates:
                    continue
                conflicts.append({
                    'Typ': 'Physische Geometrieüberschneidung',
                    'Pritsche': str(pname),
                    'Einheit_ID': f"{row_a.get('Einheit_ID', idx_a)} / {row_b.get('Einheit_ID', idx_b)}",
                    'Warnung': 'Ladegut und/oder physische Auflager durchdringen sich räumlich',
                    'Details': 'Positive X/Y/Z-Volumenüberschneidung; Kontaktflächen ohne Penetration sind zulässig.',
                })
    return pd.DataFrame(conflicts, columns=columns)


def _pinned_manual_support_chain_issues(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    min_support_ratio: float = 0.65,
) -> pd.DataFrame:
    """Validate support paths, including the planner's declared layer inserts."""
    issues: List[Dict[str, Any]] = []
    helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        return pd.DataFrame(columns=['Typ', 'Pritsche', 'Einheit_ID', 'Warnung', 'Details'])
    for _, platform in platforms_df.iterrows():
        pname = str(platform.get('Pritsche', ''))
        group = placements_df[
            placements_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(pname)
            & placements_df.get('X_mm', pd.Series(dtype=float)).notna()
        ].copy()
        if group.empty:
            continue
        base_z = safe_number(platform.get('Kantholz_erste_Lage_mm'), 0.0)
        deck_x0 = safe_number(platform.get('Überhang_hinten_mm'), 0.0)
        deck_x1 = deck_x0 + safe_number(platform.get('Länge_mm'), 0.0)
        deck_y1 = safe_number(platform.get('Breite_mm'), 0.0)
        ratio_required = max(0.0, min(1.0, safe_number(
            platform.get('Mindest_Stützbreite_%'), min_support_ratio * 100.0
        ) / 100.0))
        geometry = []
        for idx, row in group.iterrows():
            box = _row_box_values(row)
            if box is not None:
                geometry.append((idx, row, box))
        bundle_layer_bottoms = [
            box[4] for _idx, row, box in geometry
            if str(row.get('Typ', '')).strip() == 'Bund'
        ]

        def has_contact(upper: pd.Series, lower: pd.Series, lower_box: Tuple[float, ...], z0: float) -> bool:
            gap = z0 - lower_box[5]
            if -1.0 <= gap < 3.0:
                return True
            # Automatic placements store normal inserts as layer-height offsets,
            # not separate helper rows. Only the declared thickness can bridge
            # a gap; an arbitrary air gap or a floating helper remains invalid.
            if not _is_real_load_type_value(upper.get('Typ', '')):
                return False
            explicit_spacer = safe_number(upper.get('Einlage_unten_mm'), 0.0)
            bundle_layer = (
                str(upper.get('Typ', '')).strip() == 'Bund'
                or any(abs(lower_box[4] - bottom) <= 1.0 for bottom in bundle_layer_bottoms)
            )
            spacer = explicit_spacer if explicit_spacer > 0.0 else safe_number(
                platform.get('Einlage_zwischen_Lagen_mm' if bundle_layer else 'Einlage_allgemein_mm'),
                0.0,
            )
            return spacer > 0.0 and abs(gap - spacer) <= 1.0

        def covered_ratio(x0: float, y0: float, x1: float, y1: float, supports: List[Tuple[Any, pd.Series, Tuple[float, ...]]]) -> float:
            rectangles = []
            for _idx, _row, box in supports:
                ox0, ox1 = max(x0, box[0]), min(x1, box[1])
                oy0, oy1 = max(y0, box[2]), min(y1, box[3])
                if ox1 > ox0 and oy1 > oy0:
                    rectangles.append((ox0, ox1, oy0, oy1))
            area = _rect_union_area(rectangles) if rectangles else 0.0
            return min(1.0, area / max(1.0, (x1 - x0) * (y1 - y0)))

        def chain_is_grounded(idx: Any, seen: set) -> bool:
            if idx in seen:
                return False
            seen.add(idx)
            row = group.loc[idx]
            x0 = safe_number(row.get('X_mm'))
            y0 = safe_number(row.get('Y_mm'))
            z0 = safe_number(row.get('Z_mm'))
            x1 = x0 + safe_number(row.get('Länge_mm'))
            y1 = y0 + safe_number(row.get('Breite_mm'))
            if z0 <= base_z + 1.0:
                deck_area = max(0.0, min(x1, deck_x1) - max(x0, deck_x0)) * max(
                    0.0, min(y1, deck_y1) - max(y0, 0.0)
                )
                return deck_area / max(1.0, (x1 - x0) * (y1 - y0)) + 1e-6 >= ratio_required
            below = [
                item for item in geometry
                if item[0] != idx
                and has_contact(row, item[1], item[2], z0)
                and min(x1, item[2][1]) > max(x0, item[2][0])
                and min(y1, item[2][3]) > max(y0, item[2][2])
            ]
            if not below or covered_ratio(x0, y0, x1, y1, below) + 1e-6 < ratio_required:
                return False
            # Every contacting physical support must itself have a continuous path to the deck.
            return all(chain_is_grounded(item[0], set(seen)) for item in below)

        for idx, row, _box in geometry:
            if not _is_real_load_type_value(row.get('Typ', '')):
                continue
            if not chain_is_grounded(idx, set()):
                issues.append({
                    'Typ': 'Auflagekette', 'Pritsche': pname,
                    'Einheit_ID': str(row.get('Einheit_ID', '')),
                    'Warnung': 'Tragfähige Auflagekette bis zur Pritsche nicht nachgewiesen',
                    'Details': f'Mindestauflage {ratio_required * 100:.0f}% / tatsächliche Kontaktgeometrie prüfen',
                })
    issues.extend(centered_bundle_contact_issues(
        placements_df, platforms_df, _rect_union_area
    ).to_dict('records'))
    return pd.DataFrame(issues, columns=['Typ', 'Pritsche', 'Einheit_ID', 'Warnung', 'Details'])


def _pinned_manual_unloading_issues(
    placements_df: pd.DataFrame,
    source_placements_df: pd.DataFrame,
    pinned_unit_ids: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Do not introduce a new upper/lower unloading dependency relative to the source plan."""
    issues: List[Dict[str, Any]] = []
    helpers = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}

    def blocking_pairs(frame: pd.DataFrame) -> set:
        result = set()
        if frame is None or frame.empty:
            return result
        rows = frame[
            frame.get('X_mm', pd.Series(dtype=float)).notna()
            & frame.get('Y_mm', pd.Series(dtype=float)).notna()
            & frame.get('Z_mm', pd.Series(dtype=float)).notna()
            & frame.get('Typ', pd.Series(dtype=str)).astype(str).apply(_is_real_load_type_value)
            & frame.get('Pritsche', pd.Series(dtype=str)).astype(str).ne('NICHT VERLADEN')
        ]
        for pname, group in rows.groupby(rows['Pritsche'].astype(str), sort=False):
            records = list(group.iterrows())
            for _, upper in records:
                for _, lower in records:
                    if str(upper.get('Einheit_ID')) == str(lower.get('Einheit_ID')):
                        continue
                    ux, uy, uz = (safe_number(upper.get(c)) for c in ('X_mm', 'Y_mm', 'Z_mm'))
                    lx, ly, lz = (safe_number(lower.get(c)) for c in ('X_mm', 'Y_mm', 'Z_mm'))
                    if uz < lz + safe_number(lower.get('Höhe_mm')) - 1.0:
                        continue
                    if (_axis_overlap_mm(ux, ux + safe_number(upper.get('Länge_mm')), lx, lx + safe_number(lower.get('Länge_mm'))) > 0
                            and _axis_overlap_mm(uy, uy + safe_number(upper.get('Breite_mm')), ly, ly + safe_number(lower.get('Breite_mm'))) > 0):
                        result.add((str(pname), str(upper.get('Einheit_ID')), str(lower.get('Einheit_ID'))))
        return result

    source_relations = blocking_pairs(source_placements_df)
    pinned = set(str(value) for value in (pinned_unit_ids or []))
    for pname, upper_id, lower_id in blocking_pairs(placements_df) - source_relations:
        if pinned and upper_id not in pinned and lower_id not in pinned:
            continue
        issues.append({
            'Typ': 'Entladereihenfolge', 'Pritsche': pname, 'Einheit_ID': f'{upper_id} / {lower_id}',
            'Warnung': 'Neue Entlade-Abhängigkeit gegenüber Ausgangsplan',
            'Details': 'Überlappende obere Einheit blockiert eine darunterliegende Einheit',
        })
    return pd.DataFrame(issues, columns=['Typ', 'Pritsche', 'Einheit_ID', 'Warnung', 'Details'])


def _pinned_manual_classify_issues(
    issues: pd.DataFrame,
    target_platform: Optional[str],
    manual_pair_override: bool = False,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Relax only stability/access gates on the manually adjusted destination.

    Geometry, capacity, identities and all checks on automatic trips stay hard.
    Advisory acceptance is not a confirmation of transport safety.
    """
    if issues is None or issues.empty:
        return pd.DataFrame(), pd.DataFrame()
    advisory_mask = (
        bool(manual_pair_override)
        & issues.get('Pritsche', pd.Series('', index=issues.index)).astype(str).isin(
            [str(value) for value in target_platform]
            if isinstance(target_platform, (list, tuple, set)) else [str(target_platform)]
        )
        & issues.get('Typ', pd.Series('', index=issues.index)).astype(str).isin({
            'Schwerpunkt längs', 'Schwerpunkt quer', 'Auflagekette', 'Entladereihenfolge',
        })
    )
    return issues.loc[~advisory_mask].copy(), issues.loc[advisory_mask].copy()


def _manual_validate_pinned_longitudinal_pair(
    placements_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    unit_ids: List[str],
    coordinates: Dict[str, Dict[str, float]],
    target_platform: Optional[str] = None,
    include_destination_loads: bool = True,
    manual_pair_override: bool = False,
    placement_mode: str = 'pair',
) -> Dict[str, Any]:
    """Validate a longitudinal pair or one horizontal move without changing the source."""
    issues: List[Dict[str, Any]] = []
    ids = [str(value) for value in unit_ids]
    required_count = 1 if placement_mode == 'single' else 2
    if (placement_mode not in {'pair', 'single'} or len(ids) != required_count
            or len(set(ids)) != required_count):
        return {'ok': False, 'issues': pd.DataFrame([{
            'Typ': 'Manuelle Paarung', 'Einheit_ID': ', '.join(ids),
            'Warnung': ('Genau eine Verladeeinheit auswählen' if placement_mode == 'single'
                        else 'Genau zwei unterschiedliche Verladeeinheiten auswählen'), 'Details': '',
        }]), 'pinned_placements_df': pd.DataFrame(), 'support_rows_df': pd.DataFrame()}
    if placements_df is None or placements_df.empty or platforms_df is None or platforms_df.empty:
        issues.append({'Typ': 'Manuelle Paarung', 'Einheit_ID': ', '.join(ids), 'Warnung': 'Ausgangsplan oder Pritschendaten fehlen', 'Details': ''})
        return {'ok': False, 'issues': pd.DataFrame(issues), 'pinned_placements_df': pd.DataFrame(), 'support_rows_df': pd.DataFrame()}
    rows: List[pd.Series] = []
    for unit_id in ids:
        found = placements_df[
            placements_df.get('Einheit_ID', pd.Series(dtype=str)).astype(str).eq(unit_id)
            & placements_df.get('Typ', pd.Series(dtype=str)).apply(_is_real_load_type_value)
        ]
        if len(found) != 1:
            issues.append({'Typ': 'Manuelle Paarung', 'Einheit_ID': unit_id, 'Warnung': 'Einheit fehlt, ist nicht eindeutig oder ist kein einzelnes logisches Ladeobjekt', 'Details': f'{len(found)} reale Placements'})
            continue
        if str(found.iloc[0].get('Pritsche', '')) == 'NICHT VERLADEN':
            issues.append({'Typ': 'Manuelle Paarung', 'Einheit_ID': unit_id, 'Warnung': 'Nicht verladenes Element kann nicht fixiert werden', 'Details': ''})
            continue
        rows.append(found.iloc[0].copy())
    if len(rows) != required_count:
        return {'ok': False, 'issues': pd.DataFrame(issues), 'pinned_placements_df': pd.DataFrame(), 'support_rows_df': pd.DataFrame()}
    pname = str(target_platform or rows[0].get('Pritsche', ''))
    platform_rows = platforms_df[platforms_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(pname)]
    if len(platform_rows) != 1:
        issues.append({'Typ': 'Pritsche', 'Pritsche': pname, 'Warnung': 'Zielpritsche muss eindeutig in den Pritschendaten stehen', 'Details': ''})
        return {'ok': False, 'issues': pd.DataFrame(issues), 'pinned_placements_df': pd.DataFrame(), 'support_rows_df': pd.DataFrame()}
    platform = platform_rows.iloc[0]
    normalized_coordinates: Dict[str, Dict[str, float]] = {}
    pinned_rows = []
    for row in rows:
        unit_id = str(row.get('Einheit_ID', ''))
        coord = coordinates.get(unit_id, {}) if isinstance(coordinates, dict) else {}
        try:
            xyz = {axis: float(coord[f'{axis}_mm']) for axis in ('X', 'Y', 'Z')}
        except (KeyError, TypeError, ValueError):
            issues.append({'Typ': 'Position', 'Pritsche': pname, 'Einheit_ID': unit_id, 'Warnung': 'X_mm, Y_mm und Z_mm müssen als endliche Zahlen angegeben sein', 'Details': ''})
            continue
        if not all(math.isfinite(value) for value in xyz.values()):
            issues.append({'Typ': 'Position', 'Pritsche': pname, 'Einheit_ID': unit_id, 'Warnung': 'Koordinaten müssen endlich sein', 'Details': ''})
            continue
        if placement_mode == 'single' and (
            abs(xyz['Z'] - float(row['Z_mm'])) > 1e-9
            or pname != str(row['Pritsche'])
        ):
            issues.append({
                'Typ': 'Einzelverschiebung', 'Pritsche': pname, 'Einheit_ID': unit_id,
                'Warnung': 'Einzelverschiebung ändert nur X/Y; Z und Pritsche müssen unverändert bleiben',
                'Details': '',
            })
        clone = row.copy()
        clone['Pritsche'] = pname
        for col in ('Fuhre_Nr', 'Fuhrenoption', 'Pritschenname'):
            clone[col] = platform.get(col, clone.get(col))
        for axis, value in xyz.items():
            clone[f'{axis}_mm'] = value
        normalized_coordinates[unit_id] = {f'{axis}_mm': value for axis, value in xyz.items()}
        pinned_rows.append(clone)
    if len(pinned_rows) != required_count:
        return {'ok': False, 'issues': pd.DataFrame(issues), 'pinned_placements_df': pd.DataFrame(), 'support_rows_df': pd.DataFrame()}
    pair = pd.DataFrame(pinned_rows).reset_index(drop=True)
    if placement_mode == 'pair':
        first, second = pair.iloc[0], pair.iloc[1]
        if abs(safe_number(first.get('Z_mm')) - safe_number(second.get('Z_mm'))) > 1.0:
            issues.append({'Typ': 'Lage', 'Pritsche': pname, 'Einheit_ID': ', '.join(ids), 'Warnung': 'Beide Einheiten müssen auf derselben Höhenlage liegen', 'Details': ''})
        x0s = sorted((safe_number(row.get('X_mm')), safe_number(row.get('X_mm')) + safe_number(row.get('Länge_mm'))) for _, row in pair.iterrows())
        if x0s[1][0] < x0s[0][1] - 1.0:
            issues.append({'Typ': 'Längspaar', 'Pritsche': pname, 'Einheit_ID': ', '.join(ids), 'Warnung': 'Längs positionierte Einheiten dürfen sich in X nicht überlappen', 'Details': ''})
        y_intersection = min(
            safe_number(first.get('Y_mm')) + safe_number(first.get('Breite_mm')),
            safe_number(second.get('Y_mm')) + safe_number(second.get('Breite_mm')),
        ) - max(safe_number(first.get('Y_mm')), safe_number(second.get('Y_mm')))
        if y_intersection <= 1.0:
            issues.append({
                'Typ': 'Längspaar', 'Pritsche': pname, 'Einheit_ID': ', '.join(ids),
                'Warnung': 'Die Y-Fussabdrücke müssen sich für dieselbe Längsspur überlappen',
                'Details': f'Y-Überdeckung {max(0.0, y_intersection):.1f} mm',
            })
    eff_length = safe_number(platform.get('Länge_mm')) + safe_number(platform.get('Überhang_vorne_mm')) + safe_number(platform.get('Überhang_hinten_mm'))
    for _, row in pair.iterrows():
        x, y, z = (safe_number(row.get(f'{axis}_mm')) for axis in ('X', 'Y', 'Z'))
        length, width, height = (safe_number(row.get(col)) for col in ('Länge_mm', 'Breite_mm', 'Höhe_mm'))
        if min(x, y, z) < -0.1 or x + length > eff_length + 0.1 or y + width > safe_number(platform.get('Breite_mm')) + 0.1:
            issues.append({'Typ': 'Geometrie', 'Pritsche': pname, 'Einheit_ID': str(row.get('Einheit_ID')), 'Warnung': 'Position liegt ausserhalb der Pritsche', 'Details': ''})
        if z + height > safe_number(platform.get('Max_Höhe_mm')) + 0.1:
            issues.append({'Typ': 'Höhe', 'Pritsche': pname, 'Einheit_ID': str(row.get('Einheit_ID')), 'Warnung': 'Maximale Ladehöhe überschritten', 'Details': ''})
    support_rows = _pinned_manual_pair_support_rows(placements_df, pair, normalized_coordinates)
    destination_rows = pd.DataFrame()
    if bool(include_destination_loads):
        destination_rows = placements_df[
            placements_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(pname)
            & placements_df.get('Pritsche', pd.Series(dtype=str)).astype(str).ne('NICHT VERLADEN')
            & ~placements_df.get('Einheit_ID', pd.Series(dtype=str)).astype(str).isin(ids)
        ].copy()
        helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
        linked_helper_mask = (
            destination_rows.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types)
            & destination_rows.apply(
                lambda row: str(row.get('Auflager_fuer', '') or '') in ids
                or any(
                    str(row.get('Einheit_ID', '')).endswith(f'_{unit_id}')
                    or str(row.get('Einheit_ID', '')) == f'UB_{unit_id}'
                    for unit_id in ids
                ),
                axis=1,
            )
        )
        destination_rows = destination_rows[~linked_helper_mask]
    candidate = pd.concat(
        [destination_rows, pair, support_rows], ignore_index=True, sort=False
    )
    conflict = find_geometry_conflicts(candidate, pd.DataFrame([platform]))
    if not conflict.empty:
        issues.extend(conflict.to_dict('records'))
    validation_warnings = compute_loading_warnings(candidate, pd.DataFrame([platform]))
    blocking = validation_warnings[
        validation_warnings.get('Typ', pd.Series(dtype=str)).astype(str).isin({
            'Pritsche', 'Position', 'Länge', 'Breite', 'Höhe', 'Gewicht',
            'Schwerpunkt längs', 'Schwerpunkt quer', 'Breiten-/Kollisionsprüfung',
        })
    ] if not validation_warnings.empty else pd.DataFrame()
    if not blocking.empty:
        issues.extend(blocking.to_dict('records'))
    geometry_issues = _pinned_manual_geometry_issues(candidate, pd.DataFrame([platform]))
    if not geometry_issues.empty:
        issues.extend(geometry_issues.to_dict('records'))
    physical_conflicts = _pinned_manual_physical_conflicts(candidate)
    if not physical_conflicts.empty:
        issues.extend(physical_conflicts.to_dict('records'))
    chain_issues = _pinned_manual_support_chain_issues(candidate, pd.DataFrame([platform]))
    if not chain_issues.empty:
        issues.extend(chain_issues.to_dict('records'))
    blocking_issues, advisory_issues = _pinned_manual_classify_issues(
        pd.DataFrame(issues), pname, manual_pair_override
    )
    return {
        'ok': blocking_issues.empty,
        'issues': blocking_issues,
        'advisory_issues': advisory_issues,
        'pinned_placements_df': pair,
        'support_rows_df': support_rows,
        'coordinates': normalized_coordinates,
        'target_platform': pname,
    }


def _pinned_manual_plan_around_pair(
    units: pd.DataFrame, platforms: pd.DataFrame, *,
    fixed_placements_df: pd.DataFrame, search_deadline: Optional[float] = None,
    **planner_settings,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Use existing placement gates with immutable geometry already on the deck."""
    from pinned_space_search import place_around_fixed_loads
    state = init_platform_state(
        platforms.iloc[0],
        planner_settings['base_wood_height'],
        planner_settings['layer_spacer_height'],
        planner_settings['gap_length'],
    )
    for key in (
        'prevent_wide_on_narrow', 'min_support_width_ratio',
        'max_unsupported_length_mm', 'max_unsupported_side_mm',
        'max_unsupported_length_percent', 'max_unsupported_side_percent',
        'prefer_length_before_stack', 'prefer_support_quality',
    ):
        if key in planner_settings:
            state[key] = planner_settings[key]
    fixed = fixed_placements_df.copy(deep=True)
    state['placements'] = fixed.to_dict('records')
    state['_pinned_search_deadline'] = search_deadline
    state['total_weight'] = float(pd.to_numeric(fixed['Gewicht_kg'], errors='coerce').fillna(0).sum())
    state['used_length'] = float((fixed['X_mm'] + fixed['Länge_mm']).max())
    state['used_width'] = float((fixed['Y_mm'] + fixed['Breite_mm']).max())
    state['used_height'] = float((fixed['Z_mm'] + fixed['Höhe_mm']).max())
    for _, unit in units.iterrows():
        placed = place_around_fixed_loads(
            state, unit, planner_settings['allow_beside'],
            planner_settings['allow_stack'], planner_settings['allow_rotation'],
            orientations=_unit_orientations_for_state,
            candidate_x_values=_sp_candidate_x_values_for_unit,
            can_place_stable=can_place_stable, commit_place=commit_place,
            support_metrics=_support_metrics_for_candidate,
            planned_supports=_planned_support_rows_for_candidate,
            row_box=_row_box_values, boxes_overlap=_boxes_overlap_3d,
            is_real_load=_is_real_load_type_value,
        )
        if placed is None:
            break
    return pd.DataFrame(state['placements']), pd.DataFrame()


def _pinned_manual_fill_destination(parts, source_parts, fixed, platforms, standards, settings):
    """Refill a retained destination with the same immutable-geometry search."""
    from pinned_space_search import largest_fitting_prefix
    if parts.empty or fixed.empty or platforms.empty:
        return pd.DataFrame(), pd.DataFrame()
    options = dict(settings or {})
    eligible = parts
    split_attr = str(options.get('fuhre_split_attr') or '')
    if split_attr and split_attr in source_parts:
        fixed_labels = set(_pinned_manual_identity_labels(fixed))
        groups = source_parts.loc[
            source_parts['Bauteilnummer'].astype(str).str.strip().isin(fixed_labels), split_attr
        ].fillna('').astype(str)
        eligible = parts[parts[split_attr].fillna('').astype(str).isin(set(groups))]
    units = build_loading_units(
        eligible, use_bundles=bool(options.get('use_bundles', True)),
        max_bundle_weight=safe_number(options.get('max_bundle_weight'), 1000.0),
        bundle_spacer_height=safe_number(options.get('bundle_spacer_height'), 40.0),
        general_spacer_height=safe_number(options.get('general_spacer_height'), 0.0),
        same_height=bool(options.get('same_height', True)),
        same_width=bool(options.get('same_width', False)),
        same_quality=bool(options.get('same_quality', False)),
        same_profile=bool(options.get('same_profile', False)),
        label_attr=str(options.get('label_attr', 'Bauteilnummer')),
        same_attrs=options.get('same_attrs'),
    ).copy().reset_index(drop=True)
    units['Einheit_ID'] = [f'PMX{i:04d}' for i in range(len(units))]
    deck = platforms.iloc[[0]].copy()
    deck['Freigabe'] = True
    planner = dict(
        base_wood_height=safe_number(standards.get('Standard_Kantholz_erste_Lage'), 80.0),
        layer_spacer_height=safe_number(standards.get('Standard_Einlage_zwischen_Lagen'),
                                      safe_number(options.get('bundle_spacer_height'), 40.0)),
        gap_length=safe_number(standards.get('Längenversatz_je_Lage'), 100.0),
        allow_beside=bool(options.get('allow_beside', True)),
        allow_stack=bool(options.get('allow_stack', True)),
        allow_rotation=bool(options.get('allow_rotation', False)),
        bundle_order_flex_percent=0.0,
        prevent_wide_on_narrow=bool(options.get('prevent_wide_on_narrow', True)),
        min_support_width_ratio=safe_number(options.get('min_support_width_ratio'), 0.80),
        max_unsupported_length_mm=safe_number(options.get('max_unsupported_length_mm'), 0.0),
        max_unsupported_side_mm=safe_number(options.get('max_unsupported_side_mm'), 0.0),
        max_unsupported_length_percent=safe_number(options.get('max_unsupported_length_percent'), 0.0),
        max_unsupported_side_percent=safe_number(options.get('max_unsupported_side_percent'), 0.0),
        prefer_length_before_stack=bool(options.get('prefer_length_before_stack', False)),
        prefer_support_quality=bool(options.get('prefer_support_quality', True)),
    )
    loads, timed_out = largest_fitting_prefix(
        units, fixed, deck, _pinned_manual_plan_around_pair, planner
    )
    if timed_out:
        # Do not silently claim a completed search on retained destinations.
        raise RuntimeError('Freiraumsuche auf einer bereits fixierten Pritsche hat ihr Zeitbudget erreicht.')
    if loads.empty:
        return pd.DataFrame(), pd.DataFrame()
    prefix = 'K' + hashlib.sha256(str(deck.iloc[0]['Pritsche']).encode()).hexdigest()[:10]
    loads, units = _pinned_manual_namespace_replanned_ids(loads, units, fixed, prefix)
    additional = loads[~loads['Einheit_ID'].astype(str).isin(set(fixed['Einheit_ID'].astype(str)))]
    loaded_ids = set(additional.loc[
        additional['Typ'].apply(_is_real_load_type_value), 'Einheit_ID'
    ].astype(str))
    return additional, units[units['Einheit_ID'].astype(str).isin(loaded_ids)]


def _preview_pinned_manual_replan(
    source_placements_df: pd.DataFrame,
    source_platforms_df: pd.DataFrame,
    source_parts_df: pd.DataFrame,
    options_df: pd.DataFrame,
    pritschen_df: pd.DataFrame,
    standards: Dict[str, Any],
    settings: Dict[str, Any],
    unit_ids: List[str],
    target_platform: str,
    coordinates: Dict[str, Dict[str, float]],
) -> Dict[str, Any]:
    """Preview cumulative validated pairs and globally replan unfixed source parts."""
    validation = _manual_validate_pinned_longitudinal_pair(
        source_placements_df, source_platforms_df, unit_ids, coordinates, target_platform,
        include_destination_loads=False,
        manual_pair_override=bool((settings or {}).get('manual_pair_override', False)),
        placement_mode=(settings or {}).get('manual_placement_mode', 'pair'),
    )
    source_signature = _pinned_manual_source_signature(
        source_placements_df, source_platforms_df, source_parts_df, options_df, pritschen_df, settings
    )
    result: Dict[str, Any] = {
        'ok': False, 'applied': False, 'stale_source': False, 'issues': validation['issues'],
        'advisory_issues': validation.get('advisory_issues', pd.DataFrame()),
        'source_signature': source_signature, 'settings': dict(settings or {}),
        '_source_placements_df': source_placements_df.copy(deep=True),
        '_source_platforms_df': source_platforms_df.copy(deep=True),
        '_source_parts_df': source_parts_df.copy(deep=True),
        '_source_options_df': options_df.copy(deep=True),
        '_source_pritschen_df': pritschen_df.copy(deep=True),
        'unit_ids': [str(value) for value in unit_ids], 'target_platform': str(target_platform),
        'coordinates': validation.get('coordinates', {}),
        'deviation': '', 'identity_conserved': False,
    }
    if not validation['ok']:
        return result
    requests = list((settings or {}).get('retained_pairs', [])) + [{
        'unit_ids': [str(value) for value in unit_ids],
        'target_platform': str(target_platform), 'coordinates': validation['coordinates'],
    }]
    if (settings or {}).get('manual_placement_mode') == 'single':
        requests[-1]['mode'] = 'single'
    validations = [validation]
    seen_ids = set(str(value) for value in unit_ids)
    for request in requests[:-1]:
        previous_ids = set(str(value) for value in request['unit_ids'])
        if seen_ids & previous_ids:
            result['issues'] = pd.DataFrame([{
                'Typ': 'Fixierung', 'Warnung': 'Bereits fixierte Einheit erneut ausgewählt',
                'Details': 'Zuerst die betreffende Fixierung ausdrücklich lösen.',
            }])
            return result
        seen_ids.update(previous_ids)
        checked = _manual_validate_pinned_longitudinal_pair(
            source_placements_df, source_platforms_df, request['unit_ids'],
            request['coordinates'], request['target_platform'],
            include_destination_loads=False,
            manual_pair_override=bool((settings or {}).get('manual_pair_override', False)),
            placement_mode=request.get('mode', 'pair'),
        )
        if not checked['ok']:
            result['issues'] = checked['issues']
            return result
        validations.append(checked)
    fixed_destinations = list(dict.fromkeys(request['target_platform'] for request in requests))
    retained_platform_rows = source_platforms_df[
        source_platforms_df['Pritsche'].astype(str).isin(fixed_destinations)
    ].copy()
    validation['pinned_placements_df'] = pd.concat(
        [checked['pinned_placements_df'] for checked in validations], ignore_index=True, sort=False
    )
    validation['support_rows_df'] = pd.concat(
        [checked['support_rows_df'] for checked in validations], ignore_index=True, sort=False
    ).drop_duplicates(subset=['Einheit_ID']) if any(
        not checked['support_rows_df'].empty for checked in validations
    ) else pd.DataFrame()
    result['pin_requests'] = requests
    result['fixed_unit_ids'] = sorted(seen_ids)
    pair = validation['pinned_placements_df'].copy()
    pair_labels = set(_pinned_manual_identity_labels(pair))
    labels_col = 'Bauteilnummer' if 'Bauteilnummer' in source_parts_df.columns else None
    if labels_col is None:
        result['issues'] = pd.DataFrame([{
            'Typ': 'Identität', 'Warnung': 'Quelldaten benötigen Bauteilnummer für verlustfreie Paarzuordnung', 'Details': '',
        }])
        return result
    source_labels = source_parts_df[labels_col].astype(str).str.strip()
    absent = pair_labels - set(source_labels)
    if absent:
        result['issues'] = pd.DataFrame([{
            'Typ': 'Identität', 'Warnung': 'Bauteile des fixierten Paars fehlen in den Quelldaten',
            'Details': ', '.join(sorted(absent)),
        }])
        return result
    remaining_parts = source_parts_df[~source_labels.isin(pair_labels)].copy().reset_index(drop=True)
    target_source_platform = source_platforms_df[
        source_platforms_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(target_platform))
    ]
    retained_trip_number = int(
        safe_number(target_source_platform.iloc[0].get('Fuhre_Nr'), 1.0)
    ) if not target_source_platform.empty else 1

    def run_global(parts: pd.DataFrame, pinned_frame: pd.DataFrame) -> Optional[Dict[str, Any]]:
        options = dict(settings or {})
        allowed = {
            'allow_beside', 'allow_stack', 'allow_rotation', 'center_geometric', 'max_fuhren',
            'use_bundles', 'max_bundle_weight', 'bundle_spacer_height', 'general_spacer_height',
            'same_height', 'same_width', 'same_quality', 'same_profile', 'label_attr',
            'same_attrs', 'bundle_order_flex_percent', 'prevent_wide_on_narrow',
            'min_support_width_ratio', 'max_unsupported_length_mm', 'max_unsupported_side_mm',
            'max_unsupported_length_percent', 'max_unsupported_side_percent',
            'prefer_length_before_stack', 'fuhre_split_attr', 'fill_remainder_next_group',
            'prefer_stable_option', 'prefer_support_quality', 'enable_multilayer_compaction',
            'avoid_unnecessary_overhang', 'enable_area_search',
        }
        planner_settings = {key: value for key, value in options.items() if key in allowed}
        planner_settings.setdefault('allow_beside', True)
        planner_settings.setdefault('allow_stack', True)
        planner_settings.setdefault('allow_rotation', False)
        configured_max_trips = max(1, int(safe_number(planner_settings.get('max_fuhren'), 50)))
        # Original trips other than the selected pin destination are discarded
        # by the global replan. Capacity is based on retained distinct trips,
        # never on the retained trip's possibly-large numeric label (e.g. F05).
        retained_trip_count = retained_platform_rows['Fuhre_Nr'].nunique()
        if retained_trip_count > configured_max_trips:
            result['issues'] = pd.DataFrame([{
                'Typ': 'Fuhrenlimit', 'Warnung': 'Fixierte Fuhren überschreiten das eingestellte Maximum',
                'Details': f'{retained_trip_count} fixierte Fuhren / Maximum {configured_max_trips}',
            }])
            return None
        available_trip_slots = max(0, configured_max_trips - retained_trip_count)
        planner_settings['max_fuhren'] = available_trip_slots
        extra_loads = []
        extra_units = []
        for destination in fixed_destinations:
            if destination == str(target_platform) or parts.empty:
                continue
            fixed_here = pinned_frame[pinned_frame['Pritsche'].astype(str).eq(destination)]
            platform_here = retained_platform_rows[
                retained_platform_rows['Pritsche'].astype(str).eq(destination)
            ]
            try:
                filled, filled_units = _pinned_manual_fill_destination(
                    parts, source_parts_df, fixed_here, platform_here, standards, settings
                )
            except Exception as exc:
                result['issues'] = pd.DataFrame([{
                    'Typ': 'Neuberechnung', 'Warnung': 'Freiraumsuche für bestehende Fixierung fehlgeschlagen',
                    'Details': str(exc),
                }])
                return None
            if not filled.empty:
                extra_loads.append(filled)
                extra_units.append(filled_units)
                labels = set(_pinned_manual_identity_labels(filled))
                parts = parts[~parts['Bauteilnummer'].astype(str).str.strip().isin(labels)].copy()
        if not parts.empty and available_trip_slots <= 0:
            result['issues'] = pd.DataFrame([{
                'Typ': 'Fuhrenlimit', 'Warnung': 'Kein Fuhrenplatz mehr für die übrigen Einheiten',
                'Details': f'{retained_trip_count} fixierte Fuhren / Maximum {configured_max_trips}',
            }])
            return None
        try:
            planned = create_variant_a_loading_plan(
                parts, options_df, pritschen_df, standards, **planner_settings
            ) if not parts.empty else (pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame())
        except Exception as exc:
            result['issues'] = pd.DataFrame([{
                'Typ': 'Neuberechnung', 'Warnung': 'Globale Neuberechnung fehlgeschlagen', 'Details': str(exc),
            }])
            return None
        placements, summary, used_platforms, log, units = planned
        from pinned_plan_identity import restore_trip_names
        restore_trip_names(
            (placements, summary, used_platforms, log, units),
            source_platforms_df, retained_platform_rows,
        )
        placements, units = _pinned_manual_namespace_replanned_ids(
            placements,
            units,
            pinned_frame,
            f'R{retained_trip_number + 1:02d}',
        )
        if extra_loads:
            placements = pd.concat([placements] + extra_loads, ignore_index=True, sort=False)
            units = pd.concat([units] + extra_units, ignore_index=True, sort=False)
        return {
            'placements': placements, 'summary': summary, 'used_platforms': used_platforms,
            'log': log, 'units': units, 'pinned': pinned_frame,
        }

    source_real = source_placements_df[
        source_placements_df.get('Typ', pd.Series(dtype=str)).apply(_is_real_load_type_value)
        & source_placements_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(target_platform))
    ].copy()
    target_labels = set(_pinned_manual_identity_labels(source_real))
    pinned_supports = validation['support_rows_df'].copy()
    pinned_pair_supports = pd.concat([pair, pinned_supports], ignore_index=True, sort=False)
    candidate = None

    # Search with the pair already present, never plan an empty deck and discard
    # the whole fill attempt afterwards because it happens to intersect the pin.
    target_row = source_platforms_df[
        source_platforms_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(target_platform))
    ]
    if not remaining_parts.empty and not target_row.empty:
        unit_settings = dict(settings or {})
        try:
            eligible_parts = remaining_parts
            split_attr = str(unit_settings.get('fuhre_split_attr') or '')
            if split_attr and split_attr in source_parts_df.columns:
                pair_groups = source_parts_df.loc[
                    source_parts_df['Bauteilnummer'].astype(str).str.strip().isin(
                        set(_pinned_manual_identity_labels(
                            pair[pair['Pritsche'].astype(str).eq(str(target_platform))]
                        ))
                    ),
                    split_attr,
                ].fillna('').astype(str)
                eligible_parts = remaining_parts.loc[
                    remaining_parts[split_attr].fillna('').astype(str).isin(set(pair_groups))
                ].copy()
            target_units = build_loading_units(
                eligible_parts,
                use_bundles=bool(unit_settings.get('use_bundles', True)),
                max_bundle_weight=safe_number(unit_settings.get('max_bundle_weight'), 1000.0),
                bundle_spacer_height=safe_number(unit_settings.get('bundle_spacer_height'), 40.0),
                general_spacer_height=safe_number(unit_settings.get('general_spacer_height'), 0.0),
                same_height=bool(unit_settings.get('same_height', True)),
                same_width=bool(unit_settings.get('same_width', False)),
                same_quality=bool(unit_settings.get('same_quality', False)),
                same_profile=bool(unit_settings.get('same_profile', False)),
                label_attr=str(unit_settings.get('label_attr', 'Bauteilnummer')),
                same_attrs=unit_settings.get('same_attrs'),
            )
            target_units = target_units.copy().reset_index(drop=True)
            target_units['Einheit_ID'] = [f'PMR{i:04d}' for i in range(1, len(target_units) + 1)]
            trip_platform = target_row.iloc[[0]].copy().reset_index(drop=True)
            trip_platform['Freigabe'] = True
            trip_platform['Kantholz_erste_Lage_mm'] = safe_number(
                standards.get('Standard_Kantholz_erste_Lage'), 80.0
            )
            trip_platform['Einlage_zwischen_Lagen_mm'] = safe_number(
                standards.get('Standard_Einlage_zwischen_Lagen'),
                safe_number(unit_settings.get('bundle_spacer_height'), 40.0),
            )
            trip_platform['Einlage_allgemein_mm'] = safe_number(
                standards.get('Standard_Einlage_allgemein'),
                safe_number(unit_settings.get('general_spacer_height'), 0.0),
            )
            from pinned_space_search import largest_fitting_prefix
            target_loads, search_timed_out = largest_fitting_prefix(
                target_units,
                pinned_pair_supports[pinned_pair_supports['Pritsche'].astype(str).eq(str(target_platform))],
                trip_platform, _pinned_manual_plan_around_pair,
                dict(
                base_wood_height=safe_number(trip_platform.iloc[0].get('Kantholz_erste_Lage_mm')),
                layer_spacer_height=safe_number(trip_platform.iloc[0].get('Einlage_zwischen_Lagen_mm')),
                gap_length=safe_number(standards.get('Längenversatz_je_Lage'), 100.0),
                allow_beside=bool(unit_settings.get('allow_beside', True)),
                allow_stack=bool(unit_settings.get('allow_stack', True)),
                allow_rotation=bool(unit_settings.get('allow_rotation', False)),
                bundle_order_flex_percent=0.0,
                prevent_wide_on_narrow=bool(unit_settings.get('prevent_wide_on_narrow', True)),
                min_support_width_ratio=safe_number(unit_settings.get('min_support_width_ratio'), 0.80),
                max_unsupported_length_mm=safe_number(unit_settings.get('max_unsupported_length_mm'), 0.0),
                max_unsupported_side_mm=safe_number(unit_settings.get('max_unsupported_side_mm'), 0.0),
                max_unsupported_length_percent=safe_number(unit_settings.get('max_unsupported_length_percent'), 0.0),
                max_unsupported_side_percent=safe_number(unit_settings.get('max_unsupported_side_percent'), 0.0),
                prefer_length_before_stack=bool(unit_settings.get('prefer_length_before_stack', False)),
                prefer_support_quality=bool(unit_settings.get('prefer_support_quality', True)),
                ),
            )
            if search_timed_out:
                result['deviation'] = (
                    'Die Freiraumsuche auf der fixierten Pritsche hat ihr Zeitbudget erreicht. '
                    'Der übrige Plan wird geprüft, eine optimale Platzausnutzung ist nicht bestätigt.'
                )
            target_loads, target_units = _pinned_manual_namespace_replanned_ids(
                target_loads, target_units, pair, f'T{retained_trip_number:02d}'
            )
            target_real = target_loads[
                target_loads.get('Typ', pd.Series(dtype=str)).apply(_is_real_load_type_value)
            ]
            target_loaded_labels = set(_pinned_manual_identity_labels(target_real))
            if not target_real.empty and target_loaded_labels:
                target_remaining_parts = source_parts_df[
                    source_parts_df['Bauteilnummer'].astype(str).str.strip().isin(target_loaded_labels)
                ].copy()
                globally_remaining_parts = source_parts_df[
                    ~source_parts_df['Bauteilnummer'].astype(str).str.strip().isin(pair_labels | target_loaded_labels)
                ].copy().reset_index(drop=True)
                global_candidate = run_global(globally_remaining_parts, pinned_pair_supports)
                if global_candidate is not None:
                    trial_placements = pd.concat(
                        [global_candidate['placements'], target_loads, pinned_pair_supports],
                        ignore_index=True, sort=False,
                    )
                    trial_platforms = global_candidate['used_platforms'].copy()
                    trial_platforms = pd.concat(
                        [trial_platforms, retained_platform_rows], ignore_index=True, sort=False
                    )
                    trial_warnings = compute_loading_warnings(trial_placements, trial_platforms)
                    trial_blocking = trial_warnings[
                        trial_warnings.get('Typ', pd.Series(dtype=str)).astype(str).isin({
                            'Nicht verladen', 'Pritsche', 'Position', 'Länge', 'Breite', 'Höhe',
                            'Gewicht', 'Schwerpunkt längs', 'Schwerpunkt quer',
                            'Breiten-/Kollisionsprüfung',
                        })
                    ] if not trial_warnings.empty else pd.DataFrame()
                    trial_support = _pinned_manual_support_chain_issues(
                        trial_placements, trial_platforms,
                        safe_number(unit_settings.get('min_support_width_ratio'), 0.65),
                    )
                    trial_geometry = _pinned_manual_geometry_issues(trial_placements, trial_platforms)
                    trial_physical = _pinned_manual_physical_conflicts(trial_placements)
                    trial_unloading = _pinned_manual_unloading_issues(
                        trial_placements, source_placements_df,
                        sorted(seen_ids),
                    )
                    trial_identity = (
                        _pinned_manual_identity_signature(trial_placements)
                        == _pinned_manual_identity_signature(source_placements_df)
                    )
                    trial_hard_issues, _trial_advisories = _pinned_manual_classify_issues(
                        pd.concat(
                            [trial_blocking, trial_support, trial_geometry, trial_physical, trial_unloading],
                            ignore_index=True, sort=False,
                        ),
                        fixed_destinations,
                        bool((settings or {}).get('manual_pair_override', False)),
                    )
                    if (
                        trial_identity and trial_hard_issues.empty
                    ):
                        candidate = global_candidate
                        candidate['placements'] = pd.concat(
                            [global_candidate['placements'], target_loads, pinned_pair_supports],
                            ignore_index=True, sort=False,
                        )
                        candidate['used_platforms'] = trial_platforms
                        loaded_target_ids = set(target_real.get('Einheit_ID', pd.Series(dtype=str)).astype(str))
                        candidate['units'] = pd.concat(
                            [
                                global_candidate['units'],
                                target_units[target_units['Einheit_ID'].astype(str).isin(loaded_target_ids)],
                            ],
                            ignore_index=True, sort=False,
                        )
                        candidate['summary'] = recompute_summary_from_placements(
                            candidate['placements'], trial_platforms
                        )
        except Exception:
            # The target-trip attempt is opportunistic. The normal global path
            # below remains authoritative if this optional trial cannot be built.
            candidate = None
            result['deviation'] = (
                'Die Freiraumsuche auf der fixierten Pritsche konnte nicht abgeschlossen werden. '
                'Die übrigen Fuhren werden weiterhin vollständig geprüft.'
            )
    if candidate is None:
        candidate = run_global(remaining_parts, pinned_pair_supports)
    if candidate is None:
        return result
    candidate_placements = candidate['placements'].copy()
    present_ids = set(
        candidate_placements.get('Einheit_ID', pd.Series(dtype=str)).dropna().astype(str)
    ) if not candidate_placements.empty else set()
    missing_pinned_rows = pinned_pair_supports[
        ~pinned_pair_supports.get('Einheit_ID', pd.Series(dtype=str)).astype(str).isin(present_ids)
    ].copy()
    if not missing_pinned_rows.empty:
        candidate_placements = pd.concat(
            [candidate_placements, missing_pinned_rows], ignore_index=True, sort=False
        )
    target_platform_row = source_platforms_df[
        source_platforms_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(target_platform))
    ]
    used_candidate_platforms = candidate['used_platforms'].copy()
    used_candidate_platforms = pd.concat(
        [used_candidate_platforms, retained_platform_rows], ignore_index=True, sort=False
    ).drop_duplicates(subset=['Pritsche'])
    target_summary = recompute_summary_from_placements(
        candidate_placements, used_candidate_platforms
    )
    warnings = compute_loading_warnings(candidate_placements, used_candidate_platforms)
    support_issues = _pinned_manual_support_chain_issues(
        candidate_placements, used_candidate_platforms,
        safe_number((settings or {}).get('min_support_width_ratio'), 0.65),
    )
    geometry_issues = _pinned_manual_geometry_issues(
        candidate_placements, used_candidate_platforms
    )
    physical_conflicts = _pinned_manual_physical_conflicts(candidate_placements)
    unloading_issues = _pinned_manual_unloading_issues(
        candidate_placements, source_placements_df, sorted(seen_ids)
    )
    identity_ok = _pinned_manual_identity_signature(candidate_placements) == _pinned_manual_identity_signature(source_placements_df)
    blocking_types = {
        'Nicht verladen', 'Pritsche', 'Position', 'Länge', 'Breite', 'Höhe', 'Gewicht',
        'Schwerpunkt längs', 'Schwerpunkt quer', 'Breiten-/Kollisionsprüfung',
    }
    blocking = warnings[warnings.get('Typ', pd.Series(dtype=str)).astype(str).isin(blocking_types)] if not warnings.empty else pd.DataFrame()
    all_issues = pd.concat(
        [
            blocking, support_issues, geometry_issues, physical_conflicts,
            unloading_issues,
        ],
        ignore_index=True, sort=False,
    )
    all_issues, advisory_issues = _pinned_manual_classify_issues(
        all_issues, fixed_destinations, bool((settings or {}).get('manual_pair_override', False))
    )
    result['advisory_issues'] = advisory_issues
    if not identity_ok or not all_issues.empty:
        result['issues'] = all_issues if not all_issues.empty else pd.DataFrame([{
            'Typ': 'Identität',
            'Warnung': 'Identitäten der logischen Bauteile sind nicht vollständig erhalten',
            'Details': 'Kein erfolgreicher Plan ohne Fixieren anderer, nicht ausgewählter Einheiten.',
        }])
        return result
    candidate_placements = _pinned_manual_preserve_nr_pl(
        candidate_placements, source_parts_df, sorted(seen_ids)
    )
    candidate_units = _pinned_manual_preserve_nr_pl(
        pd.concat([candidate['units'], pair], ignore_index=True, sort=False),
        source_parts_df,
        sorted(seen_ids),
    )
    candidate_log = candidate['log'].copy()
    for trip_number, decks in retained_platform_rows.groupby('Fuhre_Nr'):
        trip_decks = used_candidate_platforms[
            pd.to_numeric(used_candidate_platforms['Fuhre_Nr']).eq(float(trip_number))
        ]
        trip_real = candidate_placements[
            candidate_placements['Pritsche'].astype(str).isin(set(trip_decks['Pritsche'].astype(str)))
            & candidate_placements['Typ'].apply(_is_real_load_type_value)
        ]
        trip_labels = _pinned_manual_identity_labels(trip_real)
        candidate_log = pd.concat([
            candidate_log,
            pd.DataFrame([{
                'Fuhre_Nr': trip_number, 'Fuhrenoption': decks.iloc[0].get('Fuhrenoption', ''),
                'Bauteile': len(trip_labels), 'Verladeeinheiten': len(trip_real),
                'Gewicht_kg': round(float(pd.to_numeric(trip_real['Gewicht_kg']).fillna(0).sum()), 2),
                'Pritschen': ', '.join(trip_decks['Pritsche'].astype(str)),
                'Reihenfolge': 'Manuelle Paare fixiert; übrige Einheiten global neu berechnet',
                'Erste_Bauteilnummer': trip_labels[0] if trip_labels else '',
                'Letzte_Bauteilnummer': trip_labels[-1] if trip_labels else '',
            }]),
        ], ignore_index=True, sort=False)
    # Existing supports are kept as independent rows. Never treat them as logical identities.
    result.update({
        'ok': True, 'placements_df': candidate_placements,
        'summary_df': target_summary, 'platforms_df': used_candidate_platforms,
        'units_df': candidate_units, 'fuhren_log_df': candidate_log,
        'pinned_placements_df': pair, 'support_rows_df': pinned_supports,
        'issues': pd.DataFrame(), 'identity_conserved': identity_ok,
        'advisory_issues': advisory_issues,
        'deviation': result.get('deviation', ''),
    })
    result['_preview_artifact_signature'] = _pinned_manual_preview_artifact_signature(result)
    return result


def _pinned_manual_preview_artifact_signature(preview: Dict[str, Any]) -> str:
    policy_signature = _loading_dataframe_signature(pd.DataFrame([{
        'manual_pair_override': bool(preview.get('settings', {}).get('manual_pair_override', False)),
        'target_platform': str(preview.get('target_platform', '')),
        'pin_requests': json.dumps(preview.get('pin_requests', []), sort_keys=True),
    }]))
    return policy_signature + '||' + '||'.join(
        _loading_dataframe_signature(preview.get(key))
        for key in ('placements_df', 'summary_df', 'platforms_df', 'units_df', 'fuhren_log_df')
    )


def _apply_pinned_manual_replan(
    preview: Dict[str, Any],
    current_placements_df: pd.DataFrame,
    current_platforms_df: pd.DataFrame,
    current_parts_df: Optional[pd.DataFrame] = None,
    current_options_df: Optional[pd.DataFrame] = None,
    current_pritschen_df: Optional[pd.DataFrame] = None,
    current_settings: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Return the preview plan only when all available source snapshots still match."""
    result = dict(preview or {})
    expected = str(result.get('source_signature', ''))
    actual = _pinned_manual_source_signature(
        current_placements_df, current_platforms_df, current_parts_df,
        current_options_df, current_pritschen_df,
        current_settings if current_settings is not None else result.get('settings', {}),
    )
    if current_parts_df is None or current_options_df is None or current_pritschen_df is None:
        # A stale placement/platform always invalidates the preview; optional source
        # tables allow callers without exposed widget state to apply a plan.
        comparable = _pinned_manual_source_signature(
            current_placements_df, current_platforms_df, settings=result.get('settings', {})
        )
        preview_comparable = _pinned_manual_source_signature(
            result.get('_source_placements_df'), result.get('_source_platforms_df'),
            settings=result.get('settings', {})
        )
        stale = comparable != preview_comparable
    else:
        stale = actual != expected
    if stale:
        result.update({
            'ok': False, 'applied': False, 'stale_source': True,
            'issues': pd.DataFrame([{
                'Typ': 'Veraltete Vorschau', 'Warnung': 'Ausgangsplan oder Eingaben wurden seit der Vorschau geändert',
                'Details': 'Bitte Paarplatzierung und globale Neuberechnung erneut prüfen.',
            }]),
        })
        return result
    if not bool(result.get('ok')) or not bool(result.get('identity_conserved')):
        result.update({'applied': False, 'stale_source': False})
        return result
    if (
        not result.get('_preview_artifact_signature')
        or result['_preview_artifact_signature'] != _pinned_manual_preview_artifact_signature(result)
    ):
        result.update({
            'ok': False, 'applied': False, 'stale_source': False,
            'issues': pd.DataFrame([{
                'Typ': 'Vorschau verändert',
                'Warnung': 'Planvorschau wurde nach der Sicherheitsprüfung verändert',
                'Details': 'Bitte Vorschau erneut erzeugen und prüfen.',
            }]),
        })
        return result
    source_placements = result.get('_source_placements_df', pd.DataFrame())
    source_platforms = result.get('_source_platforms_df', pd.DataFrame())
    final_placements = result.get('placements_df', pd.DataFrame())
    final_platforms = result.get('platforms_df', pd.DataFrame())
    requests = list(result.get('settings', {}).get('retained_pairs', [])) + [{
        'unit_ids': result.get('unit_ids', []), 'coordinates': result.get('coordinates', {}),
        'target_platform': result.get('target_platform'),
    }]
    if result.get('settings', {}).get('manual_placement_mode') == 'single':
        requests[-1]['mode'] = 'single'
    safety_issues: List[pd.DataFrame] = []
    if result.get('pin_requests', requests) != requests:
        safety_issues.append(pd.DataFrame([{
            'Typ': 'Fixierung', 'Warnung': 'Fixierungen stimmen nicht mit den geprüften Eingaben überein',
            'Details': 'Bitte Vorschau erneut berechnen.',
        }]))
    expected_frames = []
    fixed_ids = []
    for request in requests:
        expected_pair = _manual_validate_pinned_longitudinal_pair(
            source_placements, source_platforms, request['unit_ids'],
            request['coordinates'], request['target_platform'],
            include_destination_loads=False,
            manual_pair_override=bool(result.get('settings', {}).get('manual_pair_override', False)),
            placement_mode=request.get('mode', 'pair'),
        )
        if not expected_pair.get('ok'):
            safety_issues.append(expected_pair.get('issues', pd.DataFrame()))
        expected_frames.append(expected_pair.get('pinned_placements_df', pd.DataFrame()))
        fixed_ids.extend(str(value) for value in request['unit_ids'])
    expected_rows = pd.concat(expected_frames, ignore_index=True, sort=False)
    actual_rows = final_placements[
        final_placements.get('Einheit_ID', pd.Series(dtype=str)).astype(str).isin(
            set(fixed_ids)
        )
        & final_placements.get('Typ', pd.Series(dtype=str)).apply(_is_real_load_type_value)
    ].copy() if not final_placements.empty else pd.DataFrame()
    if (len(actual_rows) != len(fixed_ids) or len(expected_rows) != len(fixed_ids)
            or len(set(fixed_ids)) != len(fixed_ids)):
        safety_issues.append(pd.DataFrame([{
            'Typ': 'Fixiertes Paar', 'Warnung': 'Fixierte Einheiten fehlen oder sind nicht eindeutig im finalen Plan',
            'Details': '',
        }]))
    else:
        expected_by_id = expected_rows.set_index(expected_rows['Einheit_ID'].astype(str))
        for _, actual in actual_rows.iterrows():
            unit_id = str(actual.get('Einheit_ID', ''))
            if unit_id not in expected_by_id.index:
                safety_issues.append(pd.DataFrame([{
                    'Typ': 'Fixiertes Paar', 'Einheit_ID': unit_id,
                    'Warnung': 'Unerwartete Einheit im fixierten Paar', 'Details': '',
                }]))
                continue
            expected = expected_by_id.loc[unit_id]
            mismatches = [
                key for key in ('Pritsche', 'X_mm', 'Y_mm', 'Z_mm', 'Länge_mm', 'Breite_mm', 'Höhe_mm')
                if (
                    abs(safe_number(actual.get(key)) - safe_number(expected.get(key))) > 0.01
                    if key.endswith('_mm')
                    else str(actual.get(key, '')) != str(expected.get(key, ''))
                )
            ]
            if mismatches:
                safety_issues.append(pd.DataFrame([{
                    'Typ': 'Fixiertes Paar', 'Pritsche': actual.get('Pritsche', ''),
                    'Einheit_ID': unit_id,
                    'Warnung': 'Pin-Geometrie weicht von der validierten Vorschau ab',
                    'Details': ', '.join(mismatches),
                }]))
    if _pinned_manual_identity_signature(final_placements) != _pinned_manual_identity_signature(source_placements):
        safety_issues.append(pd.DataFrame([{
            'Typ': 'Identität', 'Warnung': 'Logische Bauteilidentitäten sind nicht mehr vollständig erhalten',
            'Details': '',
        }]))
    final_warnings = compute_loading_warnings(final_placements, final_platforms)
    blocking_types = {
        'Nicht verladen', 'Pritsche', 'Position', 'Länge', 'Breite', 'Höhe', 'Gewicht',
        'Schwerpunkt längs', 'Schwerpunkt quer', 'Breiten-/Kollisionsprüfung',
    }
    if not final_warnings.empty:
        blocked = final_warnings[
            final_warnings.get('Typ', pd.Series(dtype=str)).astype(str).isin(blocking_types)
        ]
        if not blocked.empty:
            safety_issues.append(blocked)
    for check in (
        _pinned_manual_geometry_issues(final_placements, final_platforms),
        _pinned_manual_physical_conflicts(final_placements),
        _pinned_manual_support_chain_issues(
            final_placements, final_platforms,
            safe_number(result.get('settings', {}).get('min_support_width_ratio'), 0.65),
        ),
        _pinned_manual_unloading_issues(
            final_placements, source_placements, fixed_ids
        ),
    ):
        if check is not None and not check.empty:
            safety_issues.append(check)
    hard_issues, advisory_issues = _pinned_manual_classify_issues(
        pd.concat(safety_issues, ignore_index=True, sort=False) if safety_issues else pd.DataFrame(),
        [request['target_platform'] for request in requests],
        bool(result.get('settings', {}).get('manual_pair_override', False)),
    )
    result['advisory_issues'] = advisory_issues
    if not hard_issues.empty:
        result.update({
            'ok': False, 'applied': False, 'stale_source': False,
            'issues': hard_issues,
        })
        return result
    result['applied'] = True
    result['stale_source'] = False
    return result


def _manual_plan_signature(placements_df: pd.DataFrame) -> str:
    """Signatur, damit manuelle Korrekturen nur zurückgesetzt werden, wenn der Automatikplan neu ist."""
    if placements_df is None or placements_df.empty:
        return 'empty'
    cols = [c for c in ['Einheit_ID', 'Bauteile_Liste', 'Bauteile', 'Pritsche', 'Länge_mm', 'Breite_mm', 'Höhe_mm'] if c in placements_df.columns]
    if not cols:
        return str(len(placements_df))
    try:
        tmp = placements_df[cols].fillna('').astype(str)
        return '|'.join(tmp.apply(lambda r: ';'.join(r.values.tolist()), axis=1).tolist())
    except Exception:
        return str(len(placements_df))


def _loading_dataframe_signature(df: Optional[pd.DataFrame]) -> str:
    """Kompakte, robuste Signatur für Eingabedaten der Automatik."""
    if df is None or df.empty:
        return 'empty'
    try:
        normalized = df.copy().fillna('').astype(str)
        return f"{','.join(map(str, normalized.columns))}:{pd.util.hash_pandas_object(normalized, index=True).sum()}"
    except Exception:
        return f"{len(df)}:{','.join(map(str, df.columns))}"


def _loading_plan_input_signature(
    parts_df: pd.DataFrame,
    options_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    settings: Dict[str, Any],
) -> str:
    """Signatur der automatischen Planparameter, ohne einen Plan neu zu rechnen."""
    settings_text = '|'.join(f'{key}={settings.get(key)!r}' for key in sorted(settings))
    return '||'.join([
        _loading_dataframe_signature(parts_df),
        _loading_dataframe_signature(options_df),
        _loading_dataframe_signature(platforms_df),
        settings_text,
    ])


def _manual_platform_signature(platforms_df: pd.DataFrame) -> str:
    """Signatur für verwendete Pritschen, damit manuelle Pritschenwerte stabil bleiben."""
    if platforms_df is None or platforms_df.empty:
        return 'empty'
    cols = [c for c in [
        'Pritsche', 'Fuhre_Nr', 'Pritschenname', 'Länge_mm', 'Breite_mm', 'Max_Höhe_mm',
        'Überhang_vorne_mm', 'Überhang_hinten_mm', 'Max_Gewicht_kg',
        'Eigengewicht_Pritsche_kg', 'Kantholz_erste_Lage_mm',
        'Einlage_zwischen_Lagen_mm', 'Einlage_allgemein_mm'
    ] if c in platforms_df.columns]
    try:
        tmp = platforms_df[cols].fillna('').astype(str)
        return '|'.join(tmp.apply(lambda r: ';'.join(r.values.tolist()), axis=1).tolist())
    except Exception:
        return str(len(platforms_df))


def _clean_manual_platforms_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Bereinigt manuell bearbeitete Pritschenparameter."""
    if df is None:
        return pd.DataFrame()
    result = df.copy()
    numeric_cols = [
        'Fuhre_Nr', 'Pritschen_Reihenfolge', 'Länge_mm', 'Breite_mm', 'Max_Höhe_mm',
        'Überhang_vorne_mm', 'Überhang_hinten_mm', 'Max_Gewicht_kg',
        'Eigengewicht_Pritsche_kg', 'Kantholz_erste_Lage_mm',
        'Einlage_zwischen_Lagen_mm', 'Einlage_allgemein_mm'
    ]
    for col in numeric_cols:
        if col in result.columns:
            result[col] = pd.to_numeric(result[col], errors='coerce').fillna(0.0)
    if 'Freigabe' in result.columns:
        result['Freigabe'] = result['Freigabe'].fillna(True)
    return result


def _manual_default_platform_editor_columns(platforms_df: pd.DataFrame) -> List[str]:
    wanted = [
        'Pritsche', 'Fuhre_Nr', 'Pritschenname', 'Länge_mm', 'Breite_mm', 'Max_Höhe_mm',
        'Überhang_vorne_mm', 'Überhang_hinten_mm', 'Max_Gewicht_kg',
        'Eigengewicht_Pritsche_kg', 'Kantholz_erste_Lage_mm',
        'Einlage_zwischen_Lagen_mm', 'Einlage_allgemein_mm'
    ]
    return [c for c in wanted if platforms_df is not None and c in platforms_df.columns]


def _manual_place_by_position(
    df: pd.DataFrame,
    row_idx: int,
    platform_row: Optional[pd.Series],
    position: str,
    layer_action: str,
    spacer_under: float = 0.0,
    custom_z: Optional[float] = None,
) -> pd.DataFrame:
    """Fachliche manuelle Vergabe: Position + Lage -> X/Y/Z."""
    if df is None or df.empty or row_idx not in df.index:
        return df
    row = df.loc[row_idx]
    length = safe_number(row.get('Länge_mm'), 0.0)
    width = safe_number(row.get('Breite_mm'), 0.0)
    height = safe_number(row.get('Höhe_mm'), 0.0)
    x_now = safe_number(row.get('X_mm'), 0.0)
    y_now = safe_number(row.get('Y_mm'), 0.0)
    z_now = safe_number(row.get('Z_mm'), 0.0)

    eff_len = _manual_effective_length(platform_row)
    p_width = safe_number(platform_row.get('Breite_mm'), 0.0) if platform_row is not None else 0.0
    base_z = safe_number(platform_row.get('Kantholz_erste_Lage_mm'), 0.0) if platform_row is not None else 0.0
    layer_spacer = safe_number(platform_row.get('Einlage_zwischen_Lagen_mm'), 0.0) if platform_row is not None else 0.0
    center_y = p_width / 2.0 if p_width > 0 else 0.0

    pos = str(position or '').lower()
    x_new = x_now
    y_new = y_now

    # X: vorne/hinten/mittig
    if 'vorne' in pos:
        x_new = max(0.0, eff_len - length) if eff_len > 0 else x_now
    elif 'hinten' in pos:
        x_new = 0.0
    elif 'x-mitte' in pos or 'x mitte' in pos or 'x mittig' in pos:
        x_new = max(0.0, (eff_len - length) / 2.0) if eff_len > 0 else x_now

    # Y: links/rechts/mittig
    if 'links' in pos:
        y_new = max(0.0, center_y - width) if p_width > 0 else y_now
    elif 'rechts' in pos:
        y_new = min(max(0.0, p_width - width), center_y) if p_width > 0 else y_now
    elif 'y-mitte' in pos or 'y mitte' in pos or 'y mittig' in pos or pos.strip() == 'mitte':
        y_new = max(0.0, (p_width - width) / 2.0) if p_width > 0 else y_now

    # Z: automatisch auf bestehende Lage in dieser Zone.
    # Keine Schaltfläche "eine Lage höher": die App sucht die höchste belegte Auflage
    # an der gewählten Position und legt das Teil/Bund darauf ab.
    z_new = z_now
    action = str(layer_action or '').lower()
    spacer_val = safe_number(spacer_under, 0.0)

    def _overlap_area(ax, ay, al, ab, bx, by, bl, bb) -> float:
        ox = max(0.0, min(ax + al, bx + bl) - max(ax, bx))
        oy = max(0.0, min(ay + ab, by + bb) - max(ay, by))
        return ox * oy

    if 'manuell' in action and custom_z is not None:
        z_new = max(0.0, safe_number(custom_z, z_now))
    elif 'ganz unten' in action:
        z_new = base_z + spacer_val
    else:
        # automatisch: auf höchste vorhandene Lage setzen, die unter der neuen
        # Position eine reale Überdeckung hat. Falls keine vorhanden ist: unten.
        best_top = base_z
        try:
            helper_types = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
            same_platform = df[
                df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(platform_row.get('Pritsche', '')))
            ].copy()
            for b_idx, b in same_platform.iterrows():
                if b_idx == row_idx:
                    continue
                if str(b.get('Typ', '')).strip() in helper_types:
                    continue
                if pd.isna(b.get('X_mm')) or pd.isna(b.get('Y_mm')) or pd.isna(b.get('Z_mm')):
                    continue
                ov = _overlap_area(
                    x_new, y_new, length, width,
                    safe_number(b.get('X_mm')), safe_number(b.get('Y_mm')),
                    safe_number(b.get('Länge_mm')), safe_number(b.get('Breite_mm')),
                )
                if ov <= 0:
                    continue
                # Nur echte Auflage zählen. Kleine Kantenberührung ignorieren.
                if ov < max(1.0, length * width * 0.10):
                    continue
                top_b = safe_number(b.get('Z_mm')) + safe_number(b.get('Höhe_mm'))
                best_top = max(best_top, top_b)
        except Exception:
            best_top = base_z
        z_new = best_top + spacer_val

    updates = {
        'X_mm': round(x_new, 1),
        'Y_mm': round(y_new, 1),
        'Z_mm': round(z_new, 1),
    }
    if platform_row is not None:
        updates.update({
            'Pritsche': str(platform_row.get('Pritsche', row.get('Pritsche', ''))),
            'Fuhre_Nr': platform_row.get('Fuhre_Nr', row.get('Fuhre_Nr')),
            'Fuhrenoption': platform_row.get('Fuhrenoption', row.get('Fuhrenoption')),
            'Pritschenname': platform_row.get('Pritschenname', row.get('Pritschenname')),
        })
    if 'Einlage_unten_mm' in df.columns:
        updates['Einlage_unten_mm'] = safe_number(spacer_under, 0.0)
    if 'Bundeinlage_mm' in df.columns:
        updates['Bundeinlage_mm'] = max(safe_number(row.get('Bundeinlage_mm'), 0.0), safe_number(spacer_under, 0.0))
    return _manual_update_row(df, row_idx, **updates)


def _build_manual_platforms_from_excel(pritschen_df: pd.DataFrame, selected_option: str, standards: Dict[str, Any]) -> pd.DataFrame:
    """Erzeugt F01-Pritschen aus der Excel-Pritschen/Fuhren-Vorlage für den manuellen Modus."""
    if pritschen_df is None or pritschen_df.empty:
        return pd.DataFrame()

    rows = pritschen_df.copy()
    if 'Fuhrenoption' in rows.columns and selected_option:
        rows = rows[rows['Fuhrenoption'].astype(str).eq(str(selected_option))].copy()
    if 'Freigabe' in rows.columns:
        try:
            rows = rows[rows['Freigabe'].astype(bool)].copy()
        except Exception:
            pass
    if rows.empty:
        return pd.DataFrame()

    sort_cols = [c for c in ['Pritschen_Reihenfolge', 'Pritschenname'] if c in rows.columns]
    if sort_cols:
        rows = rows.sort_values(sort_cols, kind='stable').reset_index(drop=True)
    else:
        rows = rows.reset_index(drop=True)

    rows['Fuhre_Nr'] = 1
    if 'Fuhrenoption' not in rows.columns:
        rows['Fuhrenoption'] = selected_option
    rows['Fuhrenoption'] = selected_option or rows['Fuhrenoption'].astype(str)
    if 'Pritschenname' not in rows.columns:
        rows['Pritschenname'] = [f'Pritsche {i+1}' for i in range(len(rows))]
    rows['Pritschenname'] = rows['Pritschenname'].astype(str)
    rows['Pritsche'] = rows.apply(lambda r: f"F01 {r['Pritschenname']}", axis=1)
    rows['Manueller_Status'] = 'Leer'

    # Defaults aus Standards ergänzen, falls Excel-Zellen leer sind.
    defaults = {
        'Kantholz_erste_Lage_mm': safe_number(standards.get('Standard_Kantholz_erste_Lage'), 80.0),
        'Einlage_zwischen_Lagen_mm': safe_number(standards.get('Standard_Einlage_zwischen_Lagen'), 40.0),
        'Einlage_allgemein_mm': safe_number(standards.get('Standard_Einlage_allgemein'), 0.0),
        'Überhang_vorne_mm': 0.0,
        'Überhang_hinten_mm': 0.0,
        'Eigengewicht_Pritsche_kg': 0.0,
    }
    for col, default in defaults.items():
        if col not in rows.columns:
            rows[col] = default
        rows[col] = pd.to_numeric(rows[col], errors='coerce').fillna(default)

    return _clean_manual_platforms_dataframe(rows)


def _build_manual_empty_placements_from_units(units_df: pd.DataFrame) -> pd.DataFrame:
    """Manueller Modus: alle Verladeeinheiten starten unverladen und werden per Tabelle gesetzt."""
    if units_df is None or units_df.empty:
        return pd.DataFrame()
    rows: List[Dict[str, Any]] = []
    for _, unit in units_df.reset_index(drop=True).iterrows():
        rows.append({
            'Fuhre_Nr': None,
            'Fuhrenoption': '',
            'Pritschenname': '',
            'Pritsche': 'NICHT VERLADEN',
            'Einheit_ID': unit.get('Einheit_ID', ''),
            'Typ': unit.get('Typ', ''),
            'Anzahl_Bauteile': int(safe_number(unit.get('Anzahl_Bauteile'), 1)),
            'Bauteile': unit.get('Bauteile', ''),
            'Bauteile_Liste': unit.get('Bauteile_Liste', unit.get('Bauteile', '')),
            'Ansicht_Attribut': unit.get('Ansicht_Attribut', ''),
            'Ansicht_Label': unit.get('Ansicht_Label', unit.get('Einheit_ID', '')),
            'Ansicht_Liste': unit.get('Ansicht_Liste', unit.get('Ansicht_Label', '')),
            'Einzellängen_mm': unit.get('Einzellängen_mm', ''),
            'Einzelbreiten_mm': unit.get('Einzelbreiten_mm', ''),
            'Einzelhöhen_mm': unit.get('Einzelhöhen_mm', ''),
            'Einlage_allgemein_mm': safe_number(unit.get('Einlage_allgemein_mm'), 0.0),
            'Bundeinlage_mm': safe_number(unit.get('Bundeinlage_mm'), 0.0),
            'Einlage_unten_mm': 0.0,
            'Einlage_oben_mm': 0.0,
            'X_mm': None,
            'Y_mm': None,
            'Z_mm': None,
            'Länge_mm': safe_number(unit.get('Länge_mm'), 0.0),
            'Breite_mm': safe_number(unit.get('Breite_mm'), 0.0),
            'Höhe_mm': safe_number(unit.get('Höhe_mm'), 0.0),
            'Drehung': 0,
            'Ebene': 'manuell nicht gesetzt',
            'Gewicht_kg': round(safe_number(unit.get('Gewicht_kg'), 0.0), 2),
            'Volumen_m3': safe_number(unit.get('Volumen_m3'), 0.0),
            'Warnung': '',
            'Manuelle_Position': 'vorne links',
            'Manuelle_Lage': 'ganz unten',
            'Z_manuell_mm': 0.0,
        })
    return clean_placements_dataframe(pd.DataFrame(rows))


def _derive_manual_position(row: pd.Series, platform_row: Optional[pd.Series]) -> str:
    """Ermittelt eine grobe Positionsbeschriftung für die manuelle Tabelle."""
    if platform_row is None or row is None or pd.isna(row.get('X_mm')) or pd.isna(row.get('Y_mm')):
        return str(row.get('Manuelle_Position', 'vorne links') or 'vorne links')
    eff_len = _manual_effective_length(platform_row)
    width = safe_number(platform_row.get('Breite_mm'), 0.0)
    x_mid = safe_number(row.get('X_mm')) + safe_number(row.get('Länge_mm')) / 2.0
    y_mid = safe_number(row.get('Y_mm')) + safe_number(row.get('Breite_mm')) / 2.0
    fb = 'vorne' if x_mid >= eff_len / 2.0 else 'hinten'
    lr = 'links' if y_mid <= width / 2.0 else 'rechts'
    return f'{fb} {lr}'


def _apply_manual_assignment_table(
    manual_df: pd.DataFrame,
    assignment_df: pd.DataFrame,
    selected_platform_row: Optional[pd.Series],
    selected_platform: str,
) -> pd.DataFrame:
    """Setzt alle in der Tabelle gewählten Verladeeinheiten auf die ausgewählte Pritsche."""
    if manual_df is None or manual_df.empty or assignment_df is None or assignment_df.empty:
        return manual_df
    result = manual_df.copy()
    id_to_idx = {str(r.get('Einheit_ID')): idx for idx, r in result.iterrows()}

    base_z = safe_number(selected_platform_row.get('Kantholz_erste_Lage_mm'), 0.0) if selected_platform_row is not None else 0.0
    for _, erow in assignment_df.iterrows():
        eid = str(erow.get('Einheit_ID', ''))
        if eid not in id_to_idx:
            continue
        idx = id_to_idx[eid]
        should_load = bool(erow.get('Verladen', False))
        if not should_load:
            if str(result.at[idx, 'Pritsche']) == str(selected_platform):
                result = _manual_update_row(
                    result, idx,
                    Pritsche='NICHT VERLADEN',
                    Fuhre_Nr=None,
                    Fuhrenoption='',
                    Pritschenname='',
                    X_mm=None,
                    Y_mm=None,
                    Z_mm=None,
                    Ebene='manuell nicht gesetzt',
                )
            continue

        position = str(erow.get('Position') or result.at[idx, 'Manuelle_Position'] if 'Manuelle_Position' in result.columns else 'vorne links')
        layer_action = str(erow.get('Lage') or 'ganz unten')
        spacer = safe_number(erow.get('Einlage unten mm'), safe_number(result.at[idx, 'Einlage_unten_mm'] if 'Einlage_unten_mm' in result.columns else 0.0))
        z_manual = safe_number(erow.get('Z manuell mm'), base_z)
        result = _manual_place_by_position(
            result,
            idx,
            selected_platform_row,
            position=position,
            layer_action=layer_action,
            spacer_under=spacer,
            custom_z=z_manual,
        )
        if 'Einlage_oben_mm' not in result.columns:
            result['Einlage_oben_mm'] = 0.0
        result.at[idx, 'Einlage_oben_mm'] = safe_number(erow.get('Einlage oben mm'), 0.0)
        if 'Manuelle_Position' not in result.columns:
            result['Manuelle_Position'] = ''
        if 'Manuelle_Lage' not in result.columns:
            result['Manuelle_Lage'] = ''
        if 'Z_manuell_mm' not in result.columns:
            result['Z_manuell_mm'] = 0.0
        result.at[idx, 'Manuelle_Position'] = position
        result.at[idx, 'Manuelle_Lage'] = layer_action
        result.at[idx, 'Z_manuell_mm'] = z_manual

    return clean_placements_dataframe(result)


_MANUAL_ZONE_LABELS = {
    'VL': 'vorne links',
    'VR': 'vorne rechts',
    'HL': 'hinten links',
    'HR': 'hinten rechts',
}
_MANUAL_ZONE_ORDER = ['VL', 'VR', 'HL', 'HR']


def _manual_zone_label(zone: str) -> str:
    return _MANUAL_ZONE_LABELS.get(str(zone or '').upper(), '')


def _manual_zone_from_label(label: str) -> str:
    txt = str(label or '').lower().strip()
    for k, v in _MANUAL_ZONE_LABELS.items():
        if txt == v:
            return k
    return str(label or '').upper().strip()


def _manual_zone_position(zone: str) -> str:
    return _manual_zone_label(zone) or 'vorne links'


def _manual_side_of_zone(zone: str) -> str:
    z = str(zone or '').upper()
    return 'links' if z in ['VL', 'HL'] else 'rechts'


def _manual_frontback_of_zone(zone: str) -> str:
    z = str(zone or '').upper()
    return 'vorne' if z in ['VL', 'VR'] else 'hinten'


def _manual_reflow_zone_platform(manual_df: pd.DataFrame, platform_row: Optional[pd.Series]) -> pd.DataFrame:
    """Berechnet X/Y/Z aus Zonen VL/VR/HL/HR. Benutzer setzt nur die Zone."""
    if manual_df is None or manual_df.empty or platform_row is None:
        return manual_df
    result = manual_df.copy()
    pname = str(platform_row.get('Pritsche', ''))
    if not pname:
        return result

    for col, default in {
        'Manuelle_Zone': '',
        'Manuelle_Reihenfolge': 0.0,
        'Einlage_unten_mm': 0.0,
        'Einlage_oben_mm': 0.0,
        'Manuelle_Position': '',
    }.items():
        if col not in result.columns:
            result[col] = default

    eff_len = _manual_effective_length(platform_row)
    p_width = safe_number(platform_row.get('Breite_mm'), 0.0)
    base_z = safe_number(platform_row.get('Kantholz_erste_Lage_mm'), 0.0)
    standard_spacer = safe_number(platform_row.get('Einlage_zwischen_Lagen_mm'), 0.0)
    center_y = p_width / 2.0 if p_width > 0 else 0.0

    p_mask = result.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(pname)
    zone_mask = result.get('Manuelle_Zone', pd.Series(dtype=str)).astype(str).str.upper().isin(_MANUAL_ZONE_ORDER)
    rows_p = result[p_mask & zone_mask].copy()
    if rows_p.empty:
        return clean_placements_dataframe(result)

    result['Manuelle_Reihenfolge'] = pd.to_numeric(result['Manuelle_Reihenfolge'], errors='coerce').fillna(0.0)

    # Wenn links nur vorne ODER nur hinten belegt ist, wird in X mittig gesetzt.
    # Sobald vorne und hinten links belegt sind, werden sie nach vorne/hinten gezogen.
    # Dasselbe gilt rechts.
    side_active = {
        'links': {
            'front': not rows_p[rows_p['Manuelle_Zone'].astype(str).str.upper().eq('VL')].empty,
            'back': not rows_p[rows_p['Manuelle_Zone'].astype(str).str.upper().eq('HL')].empty,
        },
        'rechts': {
            'front': not rows_p[rows_p['Manuelle_Zone'].astype(str).str.upper().eq('VR')].empty,
            'back': not rows_p[rows_p['Manuelle_Zone'].astype(str).str.upper().eq('HR')].empty,
        },
    }

    for zone in _MANUAL_ZONE_ORDER:
        zrows = rows_p[rows_p['Manuelle_Zone'].astype(str).str.upper().eq(zone)].copy()
        if zrows.empty:
            continue
        zrows = zrows.sort_values(['Manuelle_Reihenfolge', 'Einheit_ID'], kind='stable')
        side = _manual_side_of_zone(zone)
        fb = _manual_frontback_of_zone(zone)
        both_front_back = bool(side_active[side]['front'] and side_active[side]['back'])

        z_cursor = base_z
        for idx, row in zrows.iterrows():
            length = safe_number(row.get('Länge_mm'), 0.0)
            width = safe_number(row.get('Breite_mm'), 0.0)
            height = safe_number(row.get('Höhe_mm'), 0.0)
            spacer = safe_number(row.get('Einlage_unten_mm'), standard_spacer)

            # Y-Position: links/rechts auf halber Pritsche. Sehr breite Einheiten werden zentriert.
            if p_width > 0 and width >= p_width * 0.75:
                y_new = max(0.0, (p_width - width) / 2.0)
            elif side == 'links':
                y_new = max(0.0, center_y - width)
            else:
                y_new = min(max(0.0, p_width - width), center_y)

            # X-Position: Immer aus der Mitte heraus.
            # Wenn nur eine Zone in dieser Seite aktiv ist: mittig auf Pritschenmitte.
            # Wenn vorne + hinten aktiv sind:
            # - vorne startet an der Mitte und wächst nach vorne
            # - hinten endet an der Mitte und wächst nach hinten
            # Die Pritschenenden sind kein Anschlag für die Grundausrichtung.
            center_x = eff_len / 2.0 if eff_len > 0 else 0.0
            if not both_front_back:
                x_new = max(0.0, (eff_len - length) / 2.0) if eff_len > 0 else 0.0
            elif fb == 'vorne':
                x_new = min(max(0.0, center_x), max(0.0, eff_len - length)) if eff_len > 0 else 0.0
            else:
                x_new = max(0.0, center_x - length) if eff_len > 0 else 0.0

            z_new = max(0.0, z_cursor + spacer)
            updates = {
                'X_mm': round(x_new, 1),
                'Y_mm': round(y_new, 1),
                'Z_mm': round(z_new, 1),
                'Manuelle_Position': _manual_zone_position(zone),
                'Ebene': f'manuell {_manual_zone_position(zone)}',
            }
            result = _manual_update_row(result, idx, **updates)
            z_cursor = z_new + height

    return clean_placements_dataframe(result)


def _manual_reflow_all_zones(manual_df: pd.DataFrame, platforms_df: pd.DataFrame) -> pd.DataFrame:
    if manual_df is None or manual_df.empty or platforms_df is None or platforms_df.empty:
        return manual_df
    result = manual_df.copy()
    for _, prow in platforms_df.iterrows():
        result = _manual_reflow_zone_platform(result, prow)
    return clean_placements_dataframe(result)


def _manual_assign_unit_to_zone(
    manual_df: pd.DataFrame,
    platforms_df: pd.DataFrame,
    unit_id: str,
    platform_row: Optional[pd.Series],
    zone: str,
    spacer_under: float,
) -> pd.DataFrame:
    if manual_df is None or manual_df.empty or platform_row is None:
        return manual_df
    result = manual_df.copy()
    for col, default in {
        'Manuelle_Zone': '',
        'Manuelle_Reihenfolge': 0.0,
        'Einlage_unten_mm': 0.0,
        'Einlage_oben_mm': 0.0,
        'Manuelle_Position': '',
    }.items():
        if col not in result.columns:
            result[col] = default

    ids = result.get('Einheit_ID', pd.Series(dtype=str)).astype(str)
    matches = result.index[ids.eq(str(unit_id))].tolist()
    if not matches:
        return clean_placements_dataframe(result)
    idx = matches[0]

    max_order = pd.to_numeric(result.get('Manuelle_Reihenfolge', pd.Series(dtype=float)), errors='coerce').fillna(0.0).max()
    old_order = safe_number(result.at[idx, 'Manuelle_Reihenfolge'], 0.0)
    if old_order <= 0:
        result.at[idx, 'Manuelle_Reihenfolge'] = float(max_order) + 1.0

    result.at[idx, 'Pritsche'] = str(platform_row.get('Pritsche', ''))
    result.at[idx, 'Fuhre_Nr'] = platform_row.get('Fuhre_Nr', result.at[idx, 'Fuhre_Nr'] if 'Fuhre_Nr' in result.columns else 1)
    result.at[idx, 'Fuhrenoption'] = platform_row.get('Fuhrenoption', result.at[idx, 'Fuhrenoption'] if 'Fuhrenoption' in result.columns else '')
    result.at[idx, 'Pritschenname'] = platform_row.get('Pritschenname', result.at[idx, 'Pritschenname'] if 'Pritschenname' in result.columns else '')
    result.at[idx, 'Manuelle_Zone'] = _manual_zone_from_label(zone)
    result.at[idx, 'Manuelle_Position'] = _manual_zone_position(zone)
    result.at[idx, 'Einlage_unten_mm'] = safe_number(spacer_under, 0.0)
    result.at[idx, 'Warnung'] = str(result.at[idx, 'Warnung']) if 'Warnung' in result.columns else ''
    # Turbo-Manuell: beim Klick nur Zuordnung speichern.
    # X/Y/Z werden erst mit "Ladeplan berechnen / prüfen" fachlich berechnet.
    for col in ['X_mm', 'Y_mm', 'Z_mm']:
        if col not in result.columns:
            result[col] = None
        result.at[idx, col] = None
    if 'Ebene' not in result.columns:
        result['Ebene'] = ''
    result.at[idx, 'Ebene'] = 'Zone gesetzt, noch nicht berechnet'

    return clean_placements_dataframe(result)


def _manual_unload_unit(manual_df: pd.DataFrame, platforms_df: pd.DataFrame, unit_id: str) -> pd.DataFrame:
    if manual_df is None or manual_df.empty:
        return manual_df
    result = manual_df.copy()
    ids = result.get('Einheit_ID', pd.Series(dtype=str)).astype(str)
    matches = result.index[ids.eq(str(unit_id))].tolist()
    if not matches:
        return clean_placements_dataframe(result)
    idx = matches[0]
    for col, val in {
        'Pritsche': 'NICHT VERLADEN',
        'Fuhre_Nr': None,
        'Fuhrenoption': '',
        'Pritschenname': '',
        'X_mm': None,
        'Y_mm': None,
        'Z_mm': None,
        'Ebene': 'manuell nicht gesetzt',
        'Manuelle_Zone': '',
        'Manuelle_Position': '',
    }.items():
        if col not in result.columns:
            result[col] = ''
        result.at[idx, col] = val
    return clean_placements_dataframe(result)


def _manual_zone_grid(manual_df: pd.DataFrame, platform_name: str) -> pd.DataFrame:
    """Erzeugt eine einfache BSD-ähnliche Zonentabelle."""
    cols = ['Vorne links', 'Vorne rechts', 'Hinten links', 'Hinten rechts']
    if manual_df is None or manual_df.empty:
        return pd.DataFrame(columns=['Lage'] + cols)

    p_mask = manual_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(platform_name))
    rows = manual_df[p_mask].copy()
    if rows.empty or 'Manuelle_Zone' not in rows.columns:
        return pd.DataFrame(columns=['Lage'] + cols)

    def _label(row: pd.Series) -> str:
        b = str(row.get('Bauteile') or row.get('Einheit_ID') or '')
        return b if len(b) <= 28 else b[:25] + '...'

    stacks = {}
    for zone in _MANUAL_ZONE_ORDER:
        zr = rows[rows['Manuelle_Zone'].astype(str).str.upper().eq(zone)].copy()
        if zr.empty:
            stacks[zone] = []
        else:
            zr['Z_sort'] = pd.to_numeric(zr.get('Z_mm'), errors='coerce').fillna(0.0)
            zr = zr.sort_values(['Z_sort', 'Manuelle_Reihenfolge', 'Einheit_ID'], kind='stable')
            stacks[zone] = [_label(r) for _, r in zr.iterrows()]

    max_lage = max([len(v) for v in stacks.values()] + [0])
    if max_lage <= 0:
        return pd.DataFrame(columns=['Lage'] + cols)

    out_rows = []
    for lage in range(max_lage, 0, -1):
        out_rows.append({
            'Lage': lage,
            'Vorne links': stacks['VL'][lage - 1] if len(stacks['VL']) >= lage else '',
            'Vorne rechts': stacks['VR'][lage - 1] if len(stacks['VR']) >= lage else '',
            'Hinten links': stacks['HL'][lage - 1] if len(stacks['HL']) >= lage else '',
            'Hinten rechts': stacks['HR'][lage - 1] if len(stacks['HR']) >= lage else '',
        })
    return pd.DataFrame(out_rows)


def _manual_get_platform_status(platforms_df: pd.DataFrame, platform_name: str) -> str:
    if platforms_df is None or platforms_df.empty or 'Pritsche' not in platforms_df.columns:
        return 'Leer'
    if 'Manueller_Status' not in platforms_df.columns:
        return 'Leer'
    rows = platforms_df[platforms_df['Pritsche'].astype(str).eq(str(platform_name))]
    if rows.empty:
        return 'Leer'
    status = str(rows.iloc[0].get('Manueller_Status', '') or '').strip()
    return status or 'Leer'


def _manual_set_platform_status(platforms_df: pd.DataFrame, platform_name: str, status: str) -> pd.DataFrame:
    result = platforms_df.copy() if platforms_df is not None else pd.DataFrame()
    if result.empty or 'Pritsche' not in result.columns:
        return result
    if 'Manueller_Status' not in result.columns:
        result['Manueller_Status'] = 'Leer'
    mask = result['Pritsche'].astype(str).eq(str(platform_name))
    result.loc[mask, 'Manueller_Status'] = str(status)
    return result


def _manual_update_platform_statuses(platforms_df: pd.DataFrame, manual_df: pd.DataFrame) -> pd.DataFrame:
    """Leer/In Bearbeitung ergänzen, abgeschlossene Pritschen bleiben abgeschlossen."""
    result = platforms_df.copy() if platforms_df is not None else pd.DataFrame()
    if result.empty or 'Pritsche' not in result.columns:
        return result
    if 'Manueller_Status' not in result.columns:
        result['Manueller_Status'] = 'Leer'
    loaded_names = set()
    if manual_df is not None and not manual_df.empty and 'Pritsche' in manual_df.columns:
        loaded_names = set(manual_df[manual_df['Pritsche'].astype(str) != 'NICHT VERLADEN']['Pritsche'].astype(str).tolist())
    for idx, row in result.iterrows():
        status = str(row.get('Manueller_Status', '') or '').strip()
        if status in ['Abgeschlossen', 'Berechnet / geprüft']:
            continue
        result.at[idx, 'Manueller_Status'] = 'In Bearbeitung' if str(row.get('Pritsche')) in loaded_names else 'Leer'
    return result


def _manual_start_next_fuhre(platforms_df: pd.DataFrame) -> pd.DataFrame:
    """Erzeugt aus der vorhandenen Fuhrenoption die nächste Fuhre, z. B. F02 LKW/F02 Anhänger."""
    if platforms_df is None or platforms_df.empty:
        return platforms_df
    result = platforms_df.copy()
    if 'Fuhre_Nr' not in result.columns:
        result['Fuhre_Nr'] = 1
    result['Fuhre_Nr'] = pd.to_numeric(result['Fuhre_Nr'], errors='coerce').fillna(1).astype(int)
    max_f = int(result['Fuhre_Nr'].max()) if not result.empty else 1
    next_f = max_f + 1

    template = result[result['Fuhre_Nr'] == 1].copy()
    if template.empty:
        template = result.copy()
    new_rows = template.copy()
    new_rows['Fuhre_Nr'] = next_f
    if 'Pritschenname' not in new_rows.columns:
        new_rows['Pritschenname'] = new_rows['Pritsche'].astype(str).str.replace(r'^F\\d+\\s+', '', regex=True)
    new_rows['Pritschenname'] = new_rows['Pritschenname'].astype(str)
    new_rows['Pritsche'] = new_rows.apply(lambda r: f"F{next_f:02d} {r['Pritschenname']}", axis=1)
    new_rows['Manueller_Status'] = 'Leer'
    combined = pd.concat([result, new_rows], ignore_index=True, sort=False)
    return _clean_manual_platforms_dataframe(combined)


def _manual_validate_zone_plan(manual_df: pd.DataFrame, platforms_df: pd.DataFrame) -> pd.DataFrame:
    """Prüft vor dem fachlichen Berechnen, ob die manuelle Zonenzuordnung grundsätzlich verladen werden darf."""
    issues: List[Dict[str, Any]] = []
    if manual_df is None or manual_df.empty or platforms_df is None or platforms_df.empty:
        return pd.DataFrame(issues)

    for _, prow in platforms_df.iterrows():
        pname = str(prow.get('Pritsche', ''))
        if not pname:
            continue
        p_rows = manual_df[manual_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(pname)].copy()
        if p_rows.empty:
            continue

        eff_len = _manual_effective_length(prow)
        p_width = safe_number(prow.get('Breite_mm'), 0.0)
        max_h = safe_number(prow.get('Max_Höhe_mm'), 0.0)
        base_z = safe_number(prow.get('Kantholz_erste_Lage_mm'), 0.0)
        max_weight = safe_number(prow.get('Max_Gewicht_kg'), 0.0)
        own_weight = safe_number(prow.get('Eigengewicht_Pritsche_kg'), 0.0)

        zone_rows = p_rows[p_rows.get('Manuelle_Zone', pd.Series(dtype=str)).astype(str).str.upper().isin(_MANUAL_ZONE_ORDER)].copy()
        if zone_rows.empty:
            continue

        total_weight = safe_number(zone_rows.get('Gewicht_kg', pd.Series(dtype=float)).sum(), 0.0)
        if max_weight > 0 and total_weight + own_weight > max_weight:
            issues.append({
                'Pritsche': pname,
                'Bereich': 'Gewicht',
                'Problem': f'Ladegewicht {total_weight:.0f} kg + Eigengewicht {own_weight:.0f} kg > max. {max_weight:.0f} kg',
            })

        for zone in _MANUAL_ZONE_ORDER:
            zr = zone_rows[zone_rows['Manuelle_Zone'].astype(str).str.upper().eq(zone)].copy()
            if zr.empty:
                continue
            max_len_zone = pd.to_numeric(zr.get('Länge_mm'), errors='coerce').fillna(0.0).max()
            max_width_zone = pd.to_numeric(zr.get('Breite_mm'), errors='coerce').fillna(0.0).max()
            stack_height = base_z
            for _, r in zr.iterrows():
                stack_height += safe_number(r.get('Einlage_unten_mm'), safe_number(prow.get('Einlage_zwischen_Lagen_mm'), 0.0))
                stack_height += safe_number(r.get('Höhe_mm'), 0.0)

            if eff_len > 0 and max_len_zone > eff_len:
                issues.append({
                    'Pritsche': pname,
                    'Bereich': _manual_zone_label(zone),
                    'Problem': f'Länge {max_len_zone:.0f} mm > Lade-Länge {eff_len:.0f} mm',
                })
            if p_width > 0 and max_width_zone > p_width:
                issues.append({
                    'Pritsche': pname,
                    'Bereich': _manual_zone_label(zone),
                    'Problem': f'Breite {max_width_zone:.0f} mm > Pritschenbreite {p_width:.0f} mm',
                })
            if max_h > 0 and stack_height > max_h:
                issues.append({
                    'Pritsche': pname,
                    'Bereich': _manual_zone_label(zone),
                    'Problem': f'Stapelhöhe {stack_height:.0f} mm > max. Ladehöhe {max_h:.0f} mm',
                })

        # Center-out X-Regel: vorne und hinten auf derselben Seite wachsen ab Mitte.
        # Darum darf die Summe aus maximaler Front-Länge + maximaler Heck-Länge die Lade-Länge nicht überschreiten.
        for side_name, front_zone, back_zone in [('links', 'VL', 'HL'), ('rechts', 'VR', 'HR')]:
            front = zone_rows[zone_rows['Manuelle_Zone'].astype(str).str.upper().eq(front_zone)].copy()
            back = zone_rows[zone_rows['Manuelle_Zone'].astype(str).str.upper().eq(back_zone)].copy()
            if front.empty or back.empty:
                continue
            front_len = pd.to_numeric(front.get('Länge_mm'), errors='coerce').fillna(0.0).max()
            back_len = pd.to_numeric(back.get('Länge_mm'), errors='coerce').fillna(0.0).max()
            if eff_len > 0 and front_len + back_len > eff_len:
                issues.append({
                    'Pritsche': pname,
                    'Bereich': f'{side_name} vorne+hinten',
                    'Problem': f'Längen zusammen {front_len + back_len:.0f} mm > Lade-Länge inkl. Überstand {eff_len:.0f} mm',
                })

    return pd.DataFrame(issues)


def _manual_small_platform_overview(platforms_df: pd.DataFrame, manual_df: pd.DataFrame) -> pd.DataFrame:
    """Kleine Übersicht statt grosser Matrix: Status je Pritsche."""
    if platforms_df is None or platforms_df.empty:
        return pd.DataFrame()
    rows: List[Dict[str, Any]] = []
    for _, prow in platforms_df.iterrows():
        pname = str(prow.get('Pritsche', ''))
        p_rows = pd.DataFrame()
        if manual_df is not None and not manual_df.empty and 'Pritsche' in manual_df.columns:
            p_rows = manual_df[manual_df['Pritsche'].astype(str).eq(pname)].copy()
        count_units = int(len(p_rows)) if p_rows is not None else 0

        used_height = 0.0
        used_length = 0.0
        used_weight = 0.0
        if p_rows is not None and not p_rows.empty:
            z_vals = pd.to_numeric(p_rows.get('Z_mm'), errors='coerce')
            h_vals = pd.to_numeric(p_rows.get('Höhe_mm'), errors='coerce')
            if not (z_vals + h_vals).dropna().empty:
                used_height = float((z_vals + h_vals).dropna().max())
            x_vals = pd.to_numeric(p_rows.get('X_mm'), errors='coerce')
            l_vals = pd.to_numeric(p_rows.get('Länge_mm'), errors='coerce')
            if not x_vals.dropna().empty and not (x_vals + l_vals).dropna().empty:
                used_length = float((x_vals + l_vals).dropna().max() - x_vals.dropna().min())
            used_weight = float(pd.to_numeric(p_rows.get('Gewicht_kg'), errors='coerce').fillna(0.0).sum())

        rows.append({
            'Pritsche': pname,
            'Status': _manual_get_platform_status(platforms_df, pname),
            'Einheiten': count_units,
            'Länge': f"{used_length:.0f} / {_manual_effective_length(prow):.0f} mm",
            'Höhe': f"{used_height:.0f} / {safe_number(prow.get('Max_Höhe_mm')):.0f} mm",
            'Gewicht': f"{used_weight:.0f} / {safe_number(prow.get('Max_Gewicht_kg')):.0f} kg" if safe_number(prow.get('Max_Gewicht_kg')) > 0 else f"{used_weight:.0f} kg",
        })
    return pd.DataFrame(rows)


def _manual_platform_row(platforms_used_df: pd.DataFrame, platform_name: str) -> Optional[pd.Series]:
    if platforms_used_df is None or platforms_used_df.empty or 'Pritsche' not in platforms_used_df.columns:
        return None
    rows = platforms_used_df[platforms_used_df['Pritsche'].astype(str) == str(platform_name)]
    if rows.empty:
        return None
    return rows.iloc[0]


def _manual_effective_length(platform_row: Optional[pd.Series]) -> float:
    if platform_row is None:
        return 0.0
    return (
        safe_number(platform_row.get('Länge_mm'))
        + safe_number(platform_row.get('Überhang_vorne_mm'))
        + safe_number(platform_row.get('Überhang_hinten_mm'))
    )


def _manual_update_row(df: pd.DataFrame, row_idx: int, **updates) -> pd.DataFrame:
    result = df.copy()
    for col, val in updates.items():
        if col not in result.columns:
            result[col] = ''
        result.at[row_idx, col] = val
    if 'Ebene' in result.columns:
        old = str(result.at[row_idx, 'Ebene']) if row_idx in result.index else ''
        if 'manuell' not in old.lower():
            result.at[row_idx, 'Ebene'] = f'{old} / manuell geändert' if old else 'manuell geändert'
    return clean_placements_dataframe(result)


def _manual_split_bundle_row(df: pd.DataFrame, row_idx: int) -> pd.DataFrame:
    """Teilt einen Bund in einzelne manuell verschiebbare Bauteil-Zeilen."""
    if df is None or df.empty or row_idx not in df.index:
        return df
    row = df.loc[row_idx].copy()
    labels = [x.strip() for x in str(row.get('Bauteile_Liste') or row.get('Bauteile') or '').replace(',', '|').split('|') if x.strip()]
    if len(labels) <= 1:
        return df

    def _split_nums(value: Any, default: float, n: int) -> List[float]:
        raw = [x.strip() for x in str(value or '').split('|') if x.strip()]
        vals: List[float] = []
        for x in raw:
            try:
                vals.append(float(x))
            except Exception:
                vals.append(float(default))
        if not vals:
            vals = [float(default)]
        while len(vals) < n:
            vals.append(vals[-1])
        return vals[:n]

    n = len(labels)
    lengths = _split_nums(row.get('Einzellängen_mm'), safe_number(row.get('Länge_mm')), n)
    widths = _split_nums(row.get('Einzelbreiten_mm'), safe_number(row.get('Breite_mm')), n)
    heights = _split_nums(row.get('Einzelhöhen_mm'), safe_number(row.get('Höhe_mm')) / max(1, n), n)
    total_weight = safe_number(row.get('Gewicht_kg'), 0.0)
    total_volume = safe_number(row.get('Volumen_m3'), 0.0) if 'Volumen_m3' in df.columns else 0.0
    general_spacer = safe_number(row.get('Einlage_allgemein_mm'), 0.0)
    z_cursor = safe_number(row.get('Z_mm'), 0.0)

    new_rows: List[pd.Series] = []
    base_id = str(row.get('Einheit_ID') or 'MAN')
    for i, label in enumerate(labels):
        nr = row.copy()
        nr['Einheit_ID'] = f'{base_id}.{i+1}'
        nr['Typ'] = 'Bauteil'
        nr['Anzahl_Bauteile'] = 1
        nr['Bauteile'] = label
        nr['Bauteile_Liste'] = label
        nr['Ansicht_Label'] = label
        nr['Ansicht_Liste'] = label
        nr['Einzellängen_mm'] = str(lengths[i])
        nr['Einzelbreiten_mm'] = str(widths[i])
        nr['Einzelhöhen_mm'] = str(heights[i])
        nr['Länge_mm'] = lengths[i]
        nr['Breite_mm'] = widths[i]
        nr['Höhe_mm'] = heights[i]
        nr['Z_mm'] = round(z_cursor, 1)
        nr['Gewicht_kg'] = round(total_weight / n, 2)
        if 'Volumen_m3' in df.columns:
            nr['Volumen_m3'] = round(total_volume / n, 4) if total_volume else 0.0
        if 'Warnung' in df.columns:
            nr['Warnung'] = 'manuell aus Bund geteilt'
        if 'Ebene' in df.columns:
            nr['Ebene'] = 'manuell aus Bund geteilt'
        new_rows.append(nr)
        z_cursor += heights[i] + general_spacer

    before = df.loc[df.index < row_idx].copy()
    after = df.loc[df.index > row_idx].copy()
    result = pd.concat([before, pd.DataFrame(new_rows), after], ignore_index=True, sort=False)
    return clean_placements_dataframe(result)

def render_loading_module(uploaded_file, transport_excel_file=None, logo_file=None, parts_excel_file=None) -> None:
    st.header('Verladeplanung')

    if uploaded_file is None and parts_excel_file is None:
        st.info('Bitte laden Sie links eine BVX-Datei oder eine Bauteile-Excel für die Verladeplanung hoch.')
        st.markdown('''
        Die Verladeplanung ist getrennt von der normalen BVX-Auswertung aufgebaut.
        Sie arbeitet mit Bauteilen, Verladeeinheiten, Bunden, Fuhrenoptionen, Pritschen und Positionen.

        Falls keine BVX vorhanden ist, kann eine Excel-Datei mit Blatt **Bauteile** geladen werden.
        ''')
        return

    source_name = uploaded_file.name if uploaded_file is not None else parts_excel_file.name
    parsed_result = None
    if uploaded_file is not None:
        content = read_uploaded_text(uploaded_file)
        parser = BVXParser()
        parsed_result = parser.parse(content, uploaded_file.name)

    options_df, pritschen_df, standards, config_messages = read_transport_config_excel(transport_excel_file)
    for msg in config_messages:
        st.warning(msg)

    if transport_excel_file is not None:
        st.success(f'Pritschen-/Fuhren-Stammdaten geladen: {transport_excel_file.name}')
    else:
        st.info('Noch keine Excel-Stammdaten geladen. Es werden nur Beispielwerte verwendet.')

    st.subheader('1. Grunddaten aus BVX / Bauteile-Excel und Pritschen-Excel')
    default_density = safe_number(standards.get('Holzdichte'), 500.0)
    default_bundle_weight = safe_number(standards.get('Max_Bundgewicht'), 1000.0)
    default_base_wood = safe_number(standards.get('Standard_Kantholz_erste_Lage'), 80.0)
    default_layer_spacer = safe_number(standards.get('Standard_Einlage_zwischen_Lagen'), 40.0)
    default_general_spacer = safe_number(standards.get('Standard_Einlage_allgemein'), 0.0)
    default_gap = safe_number(standards.get('Längenversatz_je_Lage'), 100.0)

    col1, col2, col3 = st.columns([1, 1, 2])
    density = col1.number_input('Holzdichte kg/m³', min_value=100.0, max_value=1000.0, value=float(default_density), step=10.0)
    product_mode = col2.radio(
        'Produktart',
        ['BST', 'Stangen'],
        horizontal=True,
        key='product_mode_v93',
        help='Produktart wählen. Bei BST kann Breite/Höhe beim Einlesen optional getauscht werden.'
    )
    if product_mode == 'BST':
        force_swap_width_height = col3.checkbox(
            'Breite/Höhe beim Einlesen tauschen',
            value=False,
            key='bst_swap_width_height_v93',
            help='Nur aktivieren, wenn BVX oder Bauteile-Excel Breite und Höhe für BST vertauscht liefert. Passiert vor Sortierung, Bundbildung und Verladung.'
        )
        col3.caption('BST: Tausch ist wählbar. Aktiv = Breite/Höhe werden vor der Verladung getauscht.')
    else:
        force_swap_width_height = False
        col3.caption('Stangen: Breite/Höhe bleiben beim Einlesen unverändert.')

    if parsed_result is not None:
        parts_df = parts_to_dataframe(parsed_result.parts, density_kg_m3=density)
    else:
        parts_df, parts_messages = read_parts_excel_to_dataframe(parts_excel_file, density_kg_m3=density)
        for msg in parts_messages:
            st.info(msg)

    if parts_df.empty:
        st.error('Keine Bauteile vorhanden. Bitte BVX oder Bauteile-Excel prüfen.')
        return

    if force_swap_width_height:
        parts_df = swap_part_width_height(parts_df, density_kg_m3=density)
        st.info(f'Produktart {product_mode}: Breite und Höhe wurden beim Einlesen für die weitere Verladung getauscht.')
    elif product_mode == 'BST':
        st.info('Produktart BST: Breite und Höhe bleiben beim Einlesen unverändert, weil der Tausch nicht aktiviert ist.')
    else:
        st.info('Produktart Stangen: Breite und Höhe bleiben beim Einlesen unverändert.')

    col1, col2, col3, col4 = st.columns(4)
    col1.metric('Bauteile', len(parts_df))
    col2.metric('Gesamtvolumen', f"{parts_df['Volumen_m3'].sum():.3f} m³")
    col3.metric('Gesamtgewicht', f"{parts_df['Gewicht_kg'].sum():.0f} kg")
    col4.metric('Excel-Fuhrenoptionen', int(options_df['Freigegeben'].sum()) if not options_df.empty else 0)

    st.subheader('2. Projektdaten für Ladeplan-Kopf')
    st.caption('Objekt, Transport, Sachbearbeiter und Datum werden manuell eingegeben. Decke und Bauabschnitt können aus BVX-Attributen übernommen oder manuell überschrieben werden.')
    meta_fields = ['Manuell'] + _available_bvx_meta_fields(parts_df)
    mcol1, mcol2, mcol3, mcol4 = st.columns(4)
    objekt_name = mcol1.text_input('Objekt Name', value='')
    transport_name = mcol2.text_input('Transport Name / Unternehmer', value='')
    sachbearbeiter = mcol3.text_input('Sachbearbeiter', value='')
    ladeplan_datum = mcol4.text_input('Datum', value=_now_europe_zurich().strftime('%d.%m.%Y'))

    mcol5, mcol6, mcol7, mcol8 = st.columns(4)
    decke_attr = mcol5.selectbox('Decke aus BVX-Attribut', meta_fields, index=_default_attr_index(meta_fields, ['User_Attribut_2', 'BVX_User_Attribut_2', 'Name']))
    decke_auto = _unique_display_values_from_field(parts_df, decke_attr)
    decke_text = mcol6.text_input('Decke', value=decke_auto)
    bauabschnitt_attr = mcol7.selectbox('Bauabschnitt aus BVX-Attribut', meta_fields, index=_default_attr_index(meta_fields, ['Pak/Unit', 'Unit', 'BVX_Unit', 'BVX_User_Attribut_2']))
    bauabschnitt_auto = _unique_display_values_from_field(parts_df, bauabschnitt_attr)
    bauabschnitt_text = mcol8.text_input('Bauabschnitt', value=bauabschnitt_auto)

    st.caption('Orientierung fix: Vorne = X=max, Hinten = X=0, Links = Y=0, Rechts = Y=max. Diese Zuordnung ist nicht mehr verstellbar.')

    vorne_orientation = 'Vorne = X=max (rechts im Plan)'
    links_orientation = 'Links = Y=0'

    project_meta = {
        'Objekt_Name': objekt_name,
        'Transport_Name': transport_name,
        'Sachbearbeiter': sachbearbeiter,
        'Datum': ladeplan_datum,
        'Decke': decke_text,
        'Bauabschnitt': bauabschnitt_text,
        'Produktart': product_mode,
        'Breite_Höhe_Korrektur': 'getauscht' if force_swap_width_height else 'nicht getauscht',
        'Decke_Attribut': decke_attr,
        'Bauabschnitt_Attribut': bauabschnitt_attr,
        'Vorne_Orientierung': vorne_orientation,
        'Links_Orientierung': links_orientation,
    }

    # Dokument-Logo nur verwenden, wenn explizit hochgeladen.
    # Das eingebaute Logo bleibt nur App-Logo in der Seitenleiste.
    logo_bytes = None
    if logo_file is not None:
        try:
            logo_bytes = logo_file.getvalue()
        except Exception:
            logo_bytes = None

    st.subheader('3. Sortierung')
    sort_options = _unique_options([
        'Bauteilnummer', 'Pak/Unit', 'Name', 'PartId', 'Profil', 'Oberfläche', 'Qualität',
        'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg', 'Volumen_m3'
    ] + _available_bvx_meta_fields(parts_df))

    col1, col2, col3, col4 = st.columns(4)
    main_attr = col1.selectbox('Hauptattribut', sort_options, index=0)
    main_direction = col2.selectbox('Richtung Hauptattribut', ['aufsteigend', 'absteigend'], index=0)
    second_attr = col3.selectbox('Nebenattribut 1', ['Keine'] + sort_options, index=0)
    second_direction = col4.selectbox('Richtung Nebenattribut 1', ['aufsteigend', 'absteigend'], index=0)

    extra_sort_attrs: List[Tuple[str, bool]] = []
    with st.expander('Weitere Nebenattribute für Sortierung', expanded=False):
        st.caption('Die Sortierung läuft der Reihe nach: Hauptattribut → Nebenattribut 1 → Nebenattribut 2 → Nebenattribut 3 → Nebenattribut 4.')
        for sort_idx in range(2, 5):
            scol1, scol2 = st.columns(2)
            attr = scol1.selectbox(
                f'Nebenattribut {sort_idx}',
                ['Keine'] + sort_options,
                index=0,
                key=f'sort_extra_attr_{sort_idx}_v84',
            )
            direction = scol2.selectbox(
                f'Richtung Nebenattribut {sort_idx}',
                ['aufsteigend', 'absteigend'],
                index=0,
                key=f'sort_extra_dir_{sort_idx}_v84',
            )
            if attr != 'Keine':
                extra_sort_attrs.append((attr, direction == 'aufsteigend'))

    sorted_parts = sort_parts_dataframe(
        parts_df,
        main_attr=main_attr,
        main_asc=(main_direction == 'aufsteigend'),
        second_attr=second_attr,
        second_asc=(second_direction == 'aufsteigend'),
        extra_sort_attrs=extra_sort_attrs,
    )

    label_options = _unique_options(
        ['Bauteilnummer', 'Name', 'Pak/Unit', 'Bauteilnummer + Pak/Unit', 'Bauteilnummer + Name', 'Name + Pak/Unit']
        + sort_options
        + _available_bvx_meta_fields(parts_df)
    )
    default_label_index = label_options.index('Bauteilnummer') if 'Bauteilnummer' in label_options else 0
    display_label_attr = st.selectbox(
        'Beschriftung in Verladeplänen / BSD',
        label_options,
        index=default_label_index,
        key='display_label_attr_v84',
        help='Diese Auswahl bestimmt nur die Beschriftung in Ansicht, PDF und BSD. Die Sortierung bleibt separat über Hauptattribut/Nebenattribut.'
    )

    project_meta['Beschriftungsattribut'] = display_label_attr

    with st.expander('Bauteile anzeigen', expanded=False):
        st.dataframe(sorted_parts, use_container_width=True, hide_index=True)

    st.subheader('4. Bundbildung und Unterlegholz')
    st.caption('Alle Einstellungen zur Bundbildung und zu Unterleghölzern sind hier gesammelt.')

    with st.expander('4a. Bundbildung', expanded=True):
        bcol1, bcol2 = st.columns(2)
        use_bundles = bcol1.checkbox(
            'Bunde automatisch bilden',
            value=False,
            help='Aus = jedes Element bleibt eine eigene Verlade- und Abladeeinheit. Ein = mehrere passende Elemente werden als unteilbares Bund geplant.'
        )
        max_bundle_weight = bcol2.number_input('Max. Bundgewicht kg', min_value=100.0, max_value=5000.0, value=float(default_bundle_weight), step=50.0)

        bundle_match_default = [attr for attr in ['Höhe_mm'] if attr in sort_options]
        bundle_match_attrs = st.multiselect(
            'Bunde nur bilden, wenn diese Attribute gleich sind',
            sort_options,
            default=bundle_match_default,
            key='bundle_match_attrs_v88',
            disabled=not use_bundles,
            help='Wie bei der Sortierung können mehrere Attribute ausgewählt werden. Ein Bund wird nur gebildet, wenn alle ausgewählten Attribute gleich sind.'
        )
        same_height = 'Höhe_mm' in bundle_match_attrs
        same_width = 'Breite_mm' in bundle_match_attrs
        same_quality = 'Qualität' in bundle_match_attrs
        same_profile = 'Profil' in bundle_match_attrs

        bundle_overview_only = st.checkbox(
            'In Verladeplan/BSD nur Bundnummer anzeigen',
            value=False,
            help='Für kleine Stabbauteile: Im Pritschenplan und BSD steht nur B1 / B2. Die einzelnen Bauteile werden im Bund-Begleitzettel in der Excel-Datei ausgegeben.'
        )

    project_meta['Bundnummern_nur_in_Verladung'] = bool(bundle_overview_only)
    project_meta['Bundbildung_gleiche_Attribute'] = ', '.join(bundle_match_attrs) if bundle_match_attrs else ''

    with st.expander('4b. Unterlegholz / Einlagen / Längenversatz', expanded=True):
        st.caption('Kantholz = direkt auf der Pritsche. Bundeinlage/Lagenholz = zwischen Bunden/Lagen. Einlage allgemein = zwischen einzelnen Bauteilen.')
        ucol1, ucol2, ucol3, ucol4 = st.columns(4)
        base_wood_height = ucol1.number_input('Standard Kantholz erste Lage mm', min_value=0.0, max_value=300.0, value=float(default_base_wood), step=5.0)
        bundle_spacer_height = ucol2.number_input('Standard Bundeinlage / Lagenholz mm', min_value=0.0, max_value=200.0, value=float(default_layer_spacer), step=5.0)
        general_spacer_height = ucol3.number_input('Einlage allgemein zwischen jedem Bauteil mm', min_value=0.0, max_value=200.0, value=float(default_general_spacer), step=5.0, help='0 = aus. Wenn grösser 0, wird die Einlage zwischen gestapelten Einzelbauteilen und innerhalb eines Bundes eingezeichnet und in der Höhe berücksichtigt.')
        gap_length = ucol4.number_input('Längenversatz je Lage mm', min_value=0.0, max_value=500.0, value=float(default_gap), step=10.0)

    # Standards werden für die Berechnung aktualisiert. Pritschenwerte aus Excel überschreiben diese Defaults pro Pritsche.
    standards['Holzdichte'] = density
    standards['Max_Bundgewicht'] = max_bundle_weight
    standards['Standard_Kantholz_erste_Lage'] = base_wood_height
    standards['Standard_Einlage_zwischen_Lagen'] = bundle_spacer_height
    standards['Standard_Einlage_allgemein'] = general_spacer_height
    standards['Längenversatz_je_Lage'] = gap_length

    # Vorschau: globale Bundbildung nur zur ersten Orientierung.
    # Für die echte Verladung ab V21 werden Bunde erst nach der Pritschenblockwahl gebildet.
    units_preview_df = build_loading_units(
        sorted_parts,
        use_bundles=use_bundles,
        max_bundle_weight=max_bundle_weight,
        bundle_spacer_height=bundle_spacer_height,
        general_spacer_height=general_spacer_height,
        same_height=same_height,
        same_width=same_width,
        same_quality=same_quality,
        same_profile=same_profile,
        label_attr=display_label_attr,
        same_attrs=bundle_match_attrs,
    )
    units_df = units_preview_df.copy()

    st.subheader('5. Fuhrenoptionen und Pritschen aus Excel')
    st.caption('V22: Sortierung und Stapel-/Anzeige-Richtung sind getrennt. Die erste Nummer der sortierten Bundliste steht im Bund oben; physisch wird weiter von unten nach oben geladen.')

    fcol1, fcol2 = st.columns([1, 2])
    with fcol1:
        options_edit = st.data_editor(
            options_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                'Freigegeben': st.column_config.CheckboxColumn('Freigegeben'),
                'Wiederholen_bis_alles_verladen': st.column_config.CheckboxColumn('Wiederholen'),
                'Priorität': st.column_config.NumberColumn('Priorität'),
            },
            key='fuhrenoptionen_editor',
        )
    with fcol2:
        pritschen_edit = st.data_editor(
            pritschen_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                'Freigabe': st.column_config.CheckboxColumn('Aktiv'),
                'Drehen_90_erlaubt': st.column_config.CheckboxColumn('Drehen 90° hochkant'),
                'Pritschen_Reihenfolge': st.column_config.NumberColumn('Reihenfolge'),
                'Länge_mm': st.column_config.NumberColumn('Länge mm'),
                'Breite_mm': st.column_config.NumberColumn('Breite mm'),
                'Max_Höhe_mm': st.column_config.NumberColumn('Max. Höhe mm'),
                'Max_Gewicht_kg': st.column_config.NumberColumn('Max. Gesamtgewicht kg'),
                'Eigengewicht_Pritsche_kg': st.column_config.NumberColumn('Eigengewicht Pritsche kg'),
                'Kantholz_erste_Lage_mm': st.column_config.NumberColumn('Kantholz erste Lage mm'),
                'Einlage_zwischen_Lagen_mm': st.column_config.NumberColumn('Bundeinlage / Lagenholz mm'),
                'Einlage_allgemein_mm': st.column_config.NumberColumn('Einlage allgemein mm'),
            },
            key='pritschen_editor_excel',
        )

    compact_transport_strategy = st.checkbox(
        'Kompakte Fuhrenplanung bevorzugen',
        value=True,
        key='compact_transport_strategy_v127',
        help='Die zuletzt gewählte Fuhrenoption wird weiterverwendet, solange sie noch mindestens 70 % der besten Alternative lädt. Die separate Option „Nach Fläche verladen“ steuert die Platzierung.'
    )

    # Aktuelle Unterlegholz-Einstellungen global auf alle Pritschen anwenden.
    # Damit überschreiben die Eingabefelder veraltete Werte aus der Excel-Stammdatendatei.
    if not pritschen_edit.empty:
        pritschen_edit = pritschen_edit.copy()
        pritschen_edit['Kantholz_erste_Lage_mm'] = float(base_wood_height)
        pritschen_edit['Einlage_zwischen_Lagen_mm'] = float(bundle_spacer_height)
        pritschen_edit['Einlage_allgemein_mm'] = float(general_spacer_height)

    st.subheader('6. Verladeart')
    verladeart = st.radio('Verladeart wählen', ['Automatisch', 'Manuell'], horizontal=True, key='verladeart_v84')
    st.caption('Automatisch = App erstellt Vorschlag. Manuell = du setzt Bauteile/Bunde nur in Zonen; die App berechnet die genaue Lage.')

    manual_fuhrenoption = ''
    if verladeart == 'Manuell':
        option_choices_manual = options_edit['Fuhrenoption'].dropna().astype(str).drop_duplicates().tolist() if options_edit is not None and not options_edit.empty and 'Fuhrenoption' in options_edit.columns else []
        if not option_choices_manual:
            option_choices_manual = pritschen_edit['Fuhrenoption'].dropna().astype(str).drop_duplicates().tolist() if pritschen_edit is not None and not pritschen_edit.empty and 'Fuhrenoption' in pritschen_edit.columns else []
        manual_fuhrenoption = st.selectbox('Fuhrenoption für manuelle Verladung', option_choices_manual, key='manual_fuhrenoption_v84') if option_choices_manual else ''

    st.subheader('6a. Platzierung / Automatik')
    st.caption('Bei Automatik: ruhige Ausrichtung ist fest aktiv. Bei Manuell: du bestimmst nur die Zone, die Geometrie wird automatisch gesetzt.')
    col1, col2, col3, col4 = st.columns(4)
    allow_beside = col1.checkbox('Nebeneinander erlauben', value=True)
    allow_stack = col2.checkbox('Übereinander erlauben', value=True)
    allow_rotation = col3.checkbox('90° hochkant drehen erlauben, wenn Pritsche es erlaubt', value=False, help='Hochkant bedeutet: Länge bleibt gleich, Breite und Höhe werden getauscht.')
    # Ältere Sessions auf den verbleibenden dynamischen Modus migrieren.
    if st.session_state.get('longitudinal_mode_v137') == (
        'Kombiniert – dynamisch unten, kompakt oben (Test)'
    ):
        st.session_state['longitudinal_mode_v137'] = 'Dynamische Längsverladung (Test)'
    longitudinal_mode = st.radio(
        'Zusätzliche Längenoptimierung',
        [
            'Standardverladung',
            'Hintereinander – breite/mittige Elemente (Vergleich)',
            'Hintereinander – zweispurige Verladung (Vergleich)',
            'Links/Rechts + Vorne/Hinten (Test)',
            'Dynamische Längsverladung (Test)',
        ],
        # Die Beschriftung betrifft nur die Anzeige. Der interne Wert
        # bleibt unverändert, damit die Verladeverfahren und ihre
        # Berechnungssignaturen exakt gleich bleiben.
        format_func=lambda mode: (
            f'{mode} – besonders für kurze Elemente'
            if mode in {
                'Links/Rechts + Vorne/Hinten (Test)',
                'Dynamische Längsverladung (Test)',
            } else mode
        ),
        index=0,
        key='longitudinal_mode_v137',
        help='Die bewährte Hintereinander-Verladung bleibt unverändert.',
    )
    try_length_first_compare = longitudinal_mode == 'Hintereinander – breite/mittige Elemente (Vergleich)'
    flexible_lane_compare = longitudinal_mode == 'Hintereinander – zweispurige Verladung (Vergleich)'
    four_zone_compare = longitudinal_mode == 'Links/Rechts + Vorne/Hinten (Test)'
    dynamic_length_compare = longitudinal_mode == 'Dynamische Längsverladung (Test)'
    if dynamic_length_compare:
        st.caption(f'Verladelogik: {BUNDLE_LAYOUT_REVISION}')
        st.caption(
            'Besonders für kurze Elemente: unten sichere dynamische Grundbelegung, '
            'oben freie tragfähige Flächen bevorzugt nebeneinander und '
            'hintereinander nutzen statt hohe Türme zu bilden. '
            'Jede Verschiebung wird vollständig auf Auflage, Kollision, '
            'Schwerpunkt und Entnahmereihenfolge geprüft. '
            'Falls keine sichere Verdichtung möglich ist, bleibt der '
            'gültige dynamische Ladeplan unverändert.'
        )
    if four_zone_compare:
        st.caption(
            'Besonders für kurze Elemente: eigenständiger Vier-Zonen-Algorithmus '
            '(links/rechts und vorne/hinten). Andere Suchverfahren und deren '
            'Bewertung haben keinen Einfluss. Wird keine sichere Anordnung '
            'gefunden, erfolgt kein stillschweigender Rückfall auf Standard.'
        )
    if try_length_first_compare:
        flexible_width_compare = True
        st.caption(f'Flexible Breitenbelegung, Flächensuche und Fuhrenvergleich automatisch aktiv (auch für Bunde) · {WIDE_LAYOUT_REVISION}')
    else:
        flexible_width_compare = st.checkbox(
            'Flexible Breitenbelegung zusätzlich prüfen',
            value=False,
            key='flexible_width_compare_v137',
            help='Zusätzliche Varianten für z. B. 1800+200 oder 1200+600+600 mm.',
        )
    prefer_side_balance = st.checkbox(
        'Gleichmässige Seitenbeladung bevorzugen',
        value=False,
        key='prefer_side_balance_v138',
        help='Prüft zusätzliche Verladevarianten mit ausgeglichenen Stapelhöhen links/rechts, '
             'auch getrennt hinten und vorne. Nur sichere Lösungen ohne schlechteren '
             'Längsschwerpunkt, Überhang oder Ladehöhe werden übernommen. '
             'Aus = bisherige Verladung unverändert.',
    )
    center_geometric = True
    if try_length_first_compare:
        enable_area_search = True
    else:
        enable_area_search = st.checkbox(
            'Nach Fläche verladen', value=False, key='enable_area_search',
            help='Standard: freie X/Y-Lagenplanung für sichere Bauteilblöcke. '
                 'Dynamische Längsverladung: zusätzliche Suche nach freien '
                 'Auflageflächen für kurze obere Elemente, mit Vorrang für '
                 'weniger Türme. Nur sicher geprüfte Verbesserungen übernehmen. '
                 'Benötigt „Nebeneinander erlauben“. Aus = bisheriger Suchaufwand.',
        )
    max_fuhren = col4.number_input('Max. Fuhren Sicherheitslimit', min_value=1, max_value=200, value=50, step=1)
    enable_multilayer_compaction = st.checkbox(
        'Optionale Mehrlagen-Verdichtung versuchen',
        value=False,
        key='enable_multilayer_compaction_v129',
        help='Prüft passende Einzelteile oder vollständige Bunde als sichere 2D-Neupackung. Bunde bleiben ungeteilt. Die Zusatzsuche teilt sich 20 Sekunden je Pritsche und insgesamt 60 Sekunden Zeitbudget; eine begonnene Sicherheitsprüfung wird vollständig abgeschlossen. Aus lässt Verladung und Bundbildung unverändert.',
    )
    avoid_unnecessary_overhang = st.checkbox(
        'Unnötigen Überhang bei überwiegend pritschenkürzeren Elementen vermeiden',
        value=False,
        key='avoid_unnecessary_overhang_v130',
        help='Kurze Lagen bleiben innerhalb der physischen Pritsche. Längere Elemente dürfen weiterhin den notwendigen Überhang nutzen; Auflage und Stapelstruktur bleiben geschützt.',
    )

    # V111: Arbeitskopie für die eigentliche Verladung.
    # Sie darf zusätzliche Kontroll-/Gruppierungsspalten bekommen; die Original-BVX bleibt unverändert.
    sorted_parts_for_loading = sorted_parts.copy()
    effective_fuhre_split_attr = ''
    loading_group_rows: List[Dict[str, Any]] = []

    with st.expander('6b. Pritschen-Grenzen / Gruppen', expanded=False):
        st.caption('Damit können beliebige Attribut-Werte gemeinsam auf eine Pritsche geladen oder sauber getrennt werden. Beispiel: User_Attribut_2 → Etappe 3 + Etappe 6 gemeinsam.')
        gcol1, gcol2 = st.columns(2)
        fuhre_split_attr = gcol1.selectbox(
            'Fuhren/Pritschen nach Attribut trennen',
            ['Aus'] + sort_options,
            index=0,
            key='fuhre_split_attr_v111',
            help='Beliebiges Attribut wählen, z. B. User_Attribut_2, Paket, Geschoss, Qualität. Ohne Restplatz-Auffüllung wird keine nächste Gruppe auf dieselbe Fuhre geladen.'
        )
        fill_remainder_next_group = gcol2.checkbox(
            'Restplatz mit nächster Gruppe auffüllen',
            value=False,
            key='fill_remainder_next_group_v94',
            help='Aus = harte Pritschengrenze je Gruppe. Ein = nächste Gruppe darf freien Restplatz nutzen.'
        )

        effective_fuhre_split_attr = fuhre_split_attr
        if fuhre_split_attr not in ['Aus', 'Keine'] and fuhre_split_attr in sorted_parts_for_loading.columns:
            attr_values = _unique_options([
                _format_label_value(v)
                for v in sorted_parts_for_loading[fuhre_split_attr].tolist()
                if _format_label_value(v)
            ])
            st.caption(f'Vorhandene Werte in {fuhre_split_attr}: ' + (', '.join(attr_values[:30]) if attr_values else 'keine'))

            use_custom_loading_groups = st.checkbox(
                'Attributwerte individuell zu Verladegruppen zusammenfassen',
                value=False,
                key='custom_loading_groups_v111',
                help='Damit können z. B. Etappe 3 und Etappe 6 als gemeinsame Verladegruppe behandelt werden.'
            )

            if use_custom_loading_groups and attr_values:
                st.caption('Werte, die in keiner Gruppe gewählt werden, bleiben automatisch als eigene Gruppe getrennt.')
                assigned_values: Dict[str, str] = {}
                for group_idx in range(1, 4):
                    selected_values = st.multiselect(
                        f'Verladegruppe {group_idx} - Werte gemeinsam laden',
                        attr_values,
                        default=[],
                        key=f'custom_loading_group_{group_idx}_v111',
                    )
                    selected_values = _unique_options([_format_label_value(v) for v in selected_values if _format_label_value(v)])
                    if not selected_values:
                        continue
                    group_label = f'G{group_idx}: ' + ' + '.join(selected_values)
                    loading_group_rows.append({
                        'Gruppe': f'G{group_idx}',
                        'Attribut': fuhre_split_attr,
                        'Werte gemeinsam': ' + '.join(selected_values),
                        'Gruppenname': group_label,
                    })
                    for value in selected_values:
                        # Falls ein Wert aus Versehen in zwei Gruppen gewählt wird, gewinnt die erste Gruppe.
                        assigned_values.setdefault(value, group_label)

                if assigned_values:
                    sorted_parts_for_loading['Verladegruppen_Attribut'] = fuhre_split_attr
                    sorted_parts_for_loading['Verladegruppen_Wert'] = sorted_parts_for_loading[fuhre_split_attr].apply(_format_label_value)
                    sorted_parts_for_loading['Verladegruppe_App'] = sorted_parts_for_loading['Verladegruppen_Wert'].apply(
                        lambda v: assigned_values.get(_format_label_value(v), _format_label_value(v))
                    )
                    effective_fuhre_split_attr = 'Verladegruppe_App'
                    st.dataframe(pd.DataFrame(loading_group_rows), use_container_width=True, hide_index=True)

                    with st.expander('Kontrolle Bauteile mit Verladegruppe', expanded=False):
                        st.dataframe(sorted_parts_for_loading, use_container_width=True, hide_index=True)
                else:
                    st.info('Noch keine Werte in eine Verladegruppe gewählt. Es wird wie bisher nach dem Attribut getrennt.')
        elif fuhre_split_attr not in ['Aus', 'Keine']:
            st.warning(f'Das Attribut {fuhre_split_attr} wurde in den Bauteilen nicht gefunden.')

    project_meta['Pritschen_Trennattribut'] = fuhre_split_attr
    project_meta['Pritschen_Trennattribut_wirksam'] = effective_fuhre_split_attr
    project_meta['Verladegruppen'] = ' | '.join([f"{r['Gruppe']}: {r['Werte gemeinsam']}" for r in loading_group_rows]) if loading_group_rows else ''
    project_meta['Restplatz_mit_naechster_Gruppe_auffuellen'] = bool(fill_remainder_next_group)
    project_meta['Optionale_Mehrlagen_Verdichtung'] = bool(enable_multilayer_compaction)
    project_meta['Unnoetigen_Ueberhang_vermeiden'] = bool(avoid_unnecessary_overhang)

    with st.expander('6c. Verladung mit Runge', expanded=False):
        st.caption('Runge = Wand in der Mitte der Pritschenbreite. Unterhalb der Runge werden Bunde links/rechts davon platziert; oberhalb der Runge darf wieder mittig über die Runge verladen werden.')
        rcol1, rcol2, rcol3 = st.columns(3)
        runge_enabled = rcol1.checkbox('Mit Runge verladen', value=False, key='runge_enabled_v88')
        runge_thickness_mm = rcol2.number_input('Rungendicke mm', min_value=0.0, max_value=500.0, value=120.0, step=10.0, key='runge_thickness_v88')
        runge_height_mm = rcol3.number_input('Runge-Höhe / Länge mm', min_value=0.0, max_value=5000.0, value=2500.0, step=50.0, key='runge_height_v88')

    project_meta['Runge_aktiv'] = bool(runge_enabled)
    project_meta['Rungendicke_mm'] = float(runge_thickness_mm)
    project_meta['Rungenhoehe_mm'] = float(runge_height_mm)
    if not pritschen_edit.empty:
        pritschen_edit = pritschen_edit.copy()
        pritschen_edit['Runge_aktiv'] = bool(runge_enabled)
        pritschen_edit['Rungendicke_mm'] = float(runge_thickness_mm)
        pritschen_edit['Rungenhoehe_mm'] = float(runge_height_mm)

    with st.expander('6d. Bund-Reihenfolge', expanded=False):
        if not ((dynamic_length_compare or try_length_first_compare) and use_bundles):
            st.caption(
                'Die Bundfolge kann leicht gelockert werden. Es werden nur '
                'ganze Bunde verschoben; ein Bund wird nicht aufgelöst.'
            )
        if (dynamic_length_compare or try_length_first_compare) and use_bundles:
            st.caption(
                'Längsverladung mit Bunden: 0 % = feste Bundfolge. '
                'Ein Wert über 0 % prüft zusätzlich eine bewährte Bundfenster-'
                'Verladung und übernimmt sie nur, wenn alle Bunde, Auflagen '
                'und die Entnahmereihenfolge gültig bleiben. '
                'Unabhängig von der Prozentzahl werden kleinere und massgleiche '
                'Bunde unter dem maximalen Bundgewicht verglichen. '
                'Bei gleicher Teilezahl werden möglichst flache Pläne ohne Warnungen bevorzugt.'
            )
        bundle_order_flex_percent = st.number_input(
            'Bund-Reihenfolge lockern %',
            min_value=0,
            max_value=100,
            value=0,
            step=5,
            disabled=not use_bundles,
            help='Wirkt nur bei aktiver Bundbildung. Es werden ausschliesslich ganze Bunde verschoben; Einzelteile werden damit nicht umsortiert.'
        )
        effective_bundle_order_flex_percent = float(bundle_order_flex_percent) if use_bundles else 0.0
        if not use_bundles:
            st.caption('Einzelteilmodus aktiv: Die Bund-Reihenfolge hat keinen Einfluss auf die Planung.')

    project_meta['Bund_Reihenfolge_lockern_%'] = int(effective_bundle_order_flex_percent)

    st.subheader('7. Auflage / Unterbau')
    st.caption('Globale Stabilitätswerte für Hauptplanung und Kontrolle. Die selektive Neuberechnung übernimmt sie zunächst unverändert.')
    stability_presets = {
        'Kompakt': {'support': 30, 'free_length_percent': 0, 'free_side_percent': 0},
        'Ausgewogen': {'support': 35, 'free_length_percent': 0, 'free_side_percent': 0},
        'Sicher': {'support': 40, 'free_length_percent': 0, 'free_side_percent': 0},
    }
    sm1, sm2, sm3, sm4 = st.columns(4)
    stability_mode = sm1.selectbox(
        'Auflage-/Stabilitätsmodus',
        ['Kompakt', 'Ausgewogen', 'Sicher', 'Benutzerdefiniert'],
        index=1,
        key='stability_mode_v128',
    )
    if stability_mode == 'Benutzerdefiniert':
        min_support_width_percent = sm2.number_input(
            'Mindestauflagefläche %', min_value=0, max_value=100, value=35, step=5,
            key='custom_min_support_v128',
        )
        max_unsupported_length_percent = sm3.number_input(
            'Max. freier Überhang Länge %', min_value=0, max_value=100, value=25, step=5,
            key='custom_free_length_percent_v128',
        )
        max_unsupported_side_percent = sm4.number_input(
            'Max. freier Überhang seitlich %', min_value=0, max_value=100, value=25, step=5,
            key='custom_free_side_percent_v128',
        )
    else:
        preset = stability_presets[stability_mode]
        min_support_width_percent = int(preset['support'])
        max_unsupported_length_percent = int(preset['free_length_percent'])
        max_unsupported_side_percent = int(preset['free_side_percent'])
        sm2.metric('Mindestauflagefläche', f'{min_support_width_percent} %')
        sm3.metric('Harte Überhanggrenze Länge', 'Aus')
        sm4.metric('Harte Überhanggrenze seitlich', 'Aus')

    pc1, pc2 = st.columns(2)
    prevent_wide_on_narrow = pc1.checkbox(
        'Ungenügende Auflage verhindern',
        value=True,
        help='Gilt für Einzelteile und Bunde. Fläche und freie Randüberhänge werden gemeinsam geprüft.'
    )
    prefer_support_quality = pc2.checkbox(
        'Beste Auflage vor Schwerpunkt bevorzugen',
        value=True,
        help='Wenn mehrere Positionen passen, wird zuerst die besser abgestützte Position gewählt. Danach werden Schwerpunkt und Kompaktheit bewertet.'
    )

    ucol1, ucol2, ucol3, ucol4 = st.columns(4)
    consider_generated_supports = ucol1.checkbox(
        'Auflager in automatische Planung einbeziehen',
        value=True,
        key='consider_generated_supports_v127',
        help='Erzeugt nur dann Auflager, wenn die eingestellte Mindestauflage sonst nicht erreicht wird. Jedes Auflager steht bis zur physischen Pritsche oder einem tragenden unteren Element.'
    )
    support_planning_mode = ucol2.selectbox(
        'Strenge der Auflager',
        ['Nur notwendige Auflager', 'Sicherheitsorientiert (mind. 50 %)'],
        index=0,
        key='support_planning_mode_v127',
        help='Standardmässig werden keine unnötigen Auflager ergänzt. Sicherheitsorientiert erhöht das Ziel auf mindestens 50 % Auflagefläche.'
    )
    underbau_enabled = ucol3.checkbox(
        'Fertigen Plan auf Auflage prüfen',
        value=True,
        help='Kontrolliert nach der Platzierung Auflage, Überhang und Unterbau und zeigt Warnungen. Dieser Schalter verändert die automatische Platzierung nicht.'
    )
    draw_underbau_rows = ucol4.checkbox(
        'Auflager im PDF/BSD einzeichnen',
        value=False,
        help='Nur aktivieren, wenn die automatisch ermittelten Unterbau-/Auflagerklötze wirklich in Ansichten, PDF und BSD erscheinen sollen.'
    )
    min_support_ratio = float(min_support_width_percent) / 100.0
    min_underbau_height = st.number_input('Unterbau melden ab mm', min_value=0.0, max_value=500.0, value=20.0, step=5.0)
    if not bool(underbau_enabled) and bool(draw_underbau_rows):
        st.info('„Auflager im PDF/BSD einzeichnen“ wirkt nur, wenn „Unterbau / Auflage prüfen“ aktiv ist.')
        draw_underbau_rows = False

    project_meta['Unterbau_Auflage_pruefen'] = bool(underbau_enabled)
    project_meta['Auflager_im_PDF_BSD_einzeichnen'] = bool(draw_underbau_rows)
    project_meta['Auflager_bei_Verladeplanung_beruecksichtigen'] = bool(consider_generated_supports)
    project_meta['Auflager_Strenge'] = str(support_planning_mode)
    project_meta['Auflage_Stabilitaetsmodus'] = str(stability_mode)
    project_meta['Obere_Bauteile_Bunde_auf_schmaler_Auflage_verhindern'] = bool(prevent_wide_on_narrow)
    project_meta['Breiten_Bund_auf_schmaler_Auflage_verhindern'] = bool(prevent_wide_on_narrow)
    project_meta['Mindestauflagefläche_beim_Verladen_%'] = int(min_support_width_percent)
    project_meta['Mindest_Stützbreite_obere_Bunde_%'] = int(min_support_width_percent)
    project_meta['Max_freier_Überhang_Länge_%'] = int(max_unsupported_length_percent)
    project_meta['Max_freier_Überhang_seitlich_%'] = int(max_unsupported_side_percent)
    project_meta['Beste_Auflage_bevorzugen'] = bool(prefer_support_quality)
    project_meta['Mindestauflagefläche_Kontrolle_%'] = int(round(float(min_support_ratio) * 100.0))
    if not pritschen_edit.empty:
        pritschen_edit = pritschen_edit.copy()
        pritschen_edit['Breite_Bund_auf_schmal_verhindern'] = bool(prevent_wide_on_narrow)
        pritschen_edit['Mindest_Stützbreite_%'] = float(min_support_width_percent)
        pritschen_edit['Max_freier_Überhang_Länge_%'] = float(max_unsupported_length_percent)
        pritschen_edit['Max_freier_Überhang_seitlich_%'] = float(max_unsupported_side_percent)
        pritschen_edit['Auflager_bei_Verladeplanung_beruecksichtigen'] = bool(consider_generated_supports)
        pritschen_edit['Auflager_Strenge'] = str(support_planning_mode)

    diagnostic_settings = {
            'allow_beside': bool(allow_beside),
            'allow_stack': bool(allow_stack),
            'allow_rotation': bool(allow_rotation),
            'try_length_first_compare': bool(try_length_first_compare),
            'wide_layout_revision': WIDE_LAYOUT_REVISION if try_length_first_compare else '',
            'flexible_lane_compare': bool(flexible_lane_compare),
            'four_zone_compare': bool(four_zone_compare),
            'dynamic_length_compare': bool(dynamic_length_compare),
            'longitudinal_mode': str(longitudinal_mode),
            'flexible_width_compare': bool(flexible_width_compare),
            'prefer_side_balance': bool(prefer_side_balance),
            'max_fuhren': int(max_fuhren),
            'use_bundles': bool(use_bundles),
            'max_bundle_weight': float(max_bundle_weight),
            'bundle_spacer_height': float(bundle_spacer_height),
            'general_spacer_height': float(general_spacer_height),
            'same_height': bool(same_height),
            'same_width': bool(same_width),
            'same_quality': bool(same_quality),
            'same_profile': bool(same_profile),
            'label_attr': str(display_label_attr),
            'bundle_match_attrs': tuple(bundle_match_attrs or []),
            'bundle_order_flex_percent': float(effective_bundle_order_flex_percent),
            'prevent_wide_on_narrow': bool(prevent_wide_on_narrow),
            'min_support_width_percent': float(min_support_width_percent),
            'stability_mode': str(stability_mode),
            'max_unsupported_length_percent': float(max_unsupported_length_percent),
            'max_unsupported_side_percent': float(max_unsupported_side_percent),
            'prefer_support_quality': bool(prefer_support_quality),
            'consider_generated_supports': bool(consider_generated_supports),
            'support_planning_mode': str(support_planning_mode),
            'compact_transport_strategy': bool(compact_transport_strategy),
            'enable_area_search': bool(enable_area_search),
            'enable_multilayer_compaction': bool(enable_multilayer_compaction),
            'avoid_unnecessary_overhang': bool(avoid_unnecessary_overhang),
            'effective_fuhre_split_attr': str(effective_fuhre_split_attr),
            'fill_remainder_next_group': bool(fill_remainder_next_group),
            'base_wood_height': float(base_wood_height),
            'gap_length': float(gap_length),
        }
    automatic_input_signature = _loading_plan_input_signature(
        sorted_parts_for_loading,
        options_edit,
        pritschen_edit,
        diagnostic_settings,
    )
    diagnostic_current_settings = {
        **diagnostic_settings, 'verladeart': verladeart,
        'main_attr': main_attr, 'main_direction': main_direction,
        'second_attr': second_attr, 'second_direction': second_direction,
        'extra_sort_attrs': extra_sort_attrs,
        'center_geometric': bool(center_geometric),
        'underbau_enabled': bool(underbau_enabled),
        'draw_underbau_rows': bool(draw_underbau_rows),
        'front_orientation': vorne_orientation, 'left_orientation': links_orientation,
        'density_kg_m3': float(density), 'product_mode': product_mode,
        'swap_width_height': bool(force_swap_width_height),
        'bundle_overview_only': bool(bundle_overview_only),
        'min_underbau_height_mm': float(min_underbau_height),
        'wide_layout_revision': WIDE_LAYOUT_REVISION,
        'bundle_layout_revision': BUNDLE_LAYOUT_REVISION,
    }

    st.subheader('8. Verladung starten')
    st.caption('Die Verladung wird erst berechnet, wenn dieser Startknopf gedrückt wird.')
    start_col1, start_col2 = st.columns([0.8, 0.8])
    recalculate_requested = False
    pin_active = isinstance(st.session_state.get('pinned_manual_active'), dict)
    if pin_active:
        st.info('Ein manuelles Längspaar ist fixiert. Zum Neustart zuerst die Fixierung im Reiter „Manuelle Verladung“ lösen.')
    if start_col1.button('Verladung starten / neu berechnen', type='primary', key='start_loading_plan_v84', disabled=pin_active):
        st.session_state['loading_plan_started_v84'] = True
        recalculate_requested = True
        # alter manueller/automatischer Planstand wird neu aufgebaut
        for k in ['manual_plan_signature', 'manual_platform_signature', 'manual_placements_df', 'manual_platforms_df', 'automatic_loading_plan_v84', 'pinned_manual_preview']:
            st.session_state.pop(k, None)
    if start_col2.button('Verladung zurücksetzen', key='reset_loading_plan_v84', disabled=pin_active):
        st.session_state['loading_plan_started_v84'] = False
        for k in ['manual_plan_signature', 'manual_platform_signature', 'manual_placements_df', 'manual_platforms_df', 'automatic_loading_plan_v84', 'pinned_manual_preview']:
            st.session_state.pop(k, None)
        st.rerun()

    if not bool(st.session_state.get('loading_plan_started_v84', False)):
        st.info('Einstellungen prüfen und dann „Verladung starten / neu berechnen“ drücken.')
        return

    plan_is_stale = False
    if verladeart == 'Automatisch':
        stored_plan = st.session_state.get('automatic_loading_plan_v84')
        # Der aktuelle UI-Modus muss mit der tatsächlich berechneten
        # Verladungsvariante übereinstimmen. Frühere Entwicklungsstände
        # speicherten diese Auswahl nicht in der Signatur: so konnte ein
        # bereits gespeicherter Null-Ladeplan nach dem Moduswechsel ohne
        # neue Berechnung weiter angezeigt werden.
        mode_has_changed = (
            isinstance(stored_plan, dict)
            and str(stored_plan.get('longitudinal_mode', '')) != str(longitudinal_mode)
        )
        if recalculate_requested or not isinstance(stored_plan, dict) or mode_has_changed:
            diagnostic_snapshot = make_snapshot(
                diagnostic_current_settings, sorted_parts_for_loading,
                options_edit, pritschen_edit, standards,
            )
            diagnostic_started = time.perf_counter()
            placements_df, summary_df, platforms_used_df, fuhren_log_df, plan_units_df = create_variant_a_loading_plan(
                sorted_parts_for_loading,
                options_edit,
                pritschen_edit,
                standards=standards,
                allow_beside=(True if (four_zone_compare or dynamic_length_compare) else allow_beside),
                allow_stack=(True if (four_zone_compare or dynamic_length_compare) else allow_stack),
                allow_rotation=(False if (four_zone_compare or dynamic_length_compare) else allow_rotation),
                center_geometric=center_geometric,
                max_fuhren=int(max_fuhren),
                use_bundles=use_bundles,
                max_bundle_weight=max_bundle_weight,
                bundle_spacer_height=bundle_spacer_height,
                general_spacer_height=general_spacer_height,
                same_height=same_height,
                same_width=same_width,
                same_quality=same_quality,
                same_profile=same_profile,
                label_attr=display_label_attr,
                same_attrs=bundle_match_attrs,
                bundle_order_flex_percent=float(effective_bundle_order_flex_percent),
                prevent_wide_on_narrow=bool(prevent_wide_on_narrow),
                min_support_width_ratio=float(min_support_width_percent) / 100.0,
                max_unsupported_length_percent=float(max_unsupported_length_percent),
                max_unsupported_side_percent=float(max_unsupported_side_percent),
                fuhre_split_attr=effective_fuhre_split_attr,
                fill_remainder_next_group=bool(fill_remainder_next_group),
                prefer_stable_option=bool(compact_transport_strategy),
                four_zone_compare=bool(four_zone_compare),
                dynamic_length_compare=bool(dynamic_length_compare),
                wide_integrated_compare=bool(try_length_first_compare),
                prefer_length_before_stack=bool(try_length_first_compare and use_bundles),
                enable_area_search=bool(enable_area_search and not four_zone_compare and allow_beside),
                prefer_support_quality=True if (four_zone_compare or dynamic_length_compare) else bool(prefer_support_quality),
                enable_multilayer_compaction=bool(enable_multilayer_compaction and not (four_zone_compare or dynamic_length_compare)),
                avoid_unnecessary_overhang=bool(avoid_unnecessary_overhang and not (four_zone_compare or dynamic_length_compare)),
            )

            # Ein einziger dynamischer Modus: mit optionaler Flächensuche.
            dynamic_layered_report = list(
                placements_df.attrs.get('dynamic_layered_report', [])
            ) if dynamic_length_compare else []
            diagnostic_runs = {'standard': placements_df.attrs.get('loading_diagnostics')}
            comparison_text = ''
            if dynamic_length_compare:
                area_text = (
                    ' Zusatzsuche „Nach Fläche verladen“ aktiv: freie '
                    'X/Y-Positionen zusätzlich geprüft; ausschließlich '
                    'sichere Verbesserungen werden übernommen.'
                    if enable_area_search and allow_beside else ''
                )
                has_placed = (
                    placements_df is not None and not placements_df.empty
                    and placements_df['Pritsche'].astype(str).ne('NICHT VERLADEN').any()
                )
                comparison_text = (
                    'Dynamische Längsverladung berechnet und obere Kurzbauteile '
                    'auf freien Auflageflächen verteilt. '
                    + ', '.join(
                        f'{d["Pritsche"]}: {d["Höhe vorher mm"]:.0f} auf '
                        f'{d["Höhe nachher mm"]:.0f} mm, '
                        f'{d["Neu verteilte kurze Elemente"]} Elemente'
                        for d in dynamic_layered_report
                    )
                    if has_placed and dynamic_layered_report else (
                        'Dynamische Längsverladung eigenständig berechnet; '
                        'keine sicherere/flachere obere Flächenbelegung gefunden.'
                        if has_placed else
                        'Dynamische Längsverladung: keine gültige Anordnung '
                        'gefunden. Bitte die freigegebenen Pritschen und '
                        'die Diagnose Längsverladung prüfen.'
                    )
                )
                if (has_placed and use_bundles and not plan_units_df.empty
                        and plan_units_df['Bundbildung'].astype(str).str.contains(
                            'Bundflächen längs verteilt', regex=False).any()):
                    comparison_text = (
                        'Dynamische Längsverladung: Bundflächen längs verteilt – '
                        'geprüfte alternative Platzierung übernommen. '
                        'Bunde und Einzelteile sind als ganze Ladeeinheiten auf '
                        'freien Auflageflächen verteilt.'
                    )
                comparison_text += area_text
            if four_zone_compare:
                # Eigenständiger Modus: nicht gegen die Standard-Verladung
                # verlieren, nur weil deren Bewertungsfunktion anders gewichtet.
                has_placed = (placements_df is not None and not placements_df.empty
                    and placements_df['Pritsche'].astype(str).ne('NICHT VERLADEN').any())
                comparison_text = (
                    'Vier-Zonen-Modus eigenständig berechnet; kein Standardvergleich.'
                    if has_placed else
                    'Vier-Zonen-Modus: keine nach allen Sicherheits- und Reihenfolgeprüfungen '
                    'gültige Anordnung. Keine Standard-Verladung als Ersatz übernommen.'
                )
            if bool(try_length_first_compare or flexible_lane_compare or flexible_width_compare or prefer_side_balance) and not (four_zone_compare or dynamic_length_compare or (try_length_first_compare and use_bundles)):
                standard_fuhren = len(fuhren_log_df) if fuhren_log_df is not None else 0
                # Eine Fuhre mit mehreren Pritschen braucht bei aktivierter
                # Seitenbalance ebenfalls den Variantenvergleich.
                standard_platform_count = len(platforms_used_df) if platforms_used_df is not None else 0
                balance_comparison_needed = bool(prefer_side_balance) and standard_platform_count >= 2
                if standard_fuhren == 0 and not balance_comparison_needed:
                    comparison_text = 'Variantenvergleich: Standard enthält keine Fuhre; keine zweite Berechnung nötig.'
                else:
                    with st.spinner('Alternative: zuerst hintereinander versuchen ...'):
                        alternative = create_variant_a_loading_plan(
                            sorted_parts_for_loading,
                            options_edit,
                            pritschen_edit,
                            standards=standards,
                            allow_beside=allow_beside,
                            allow_stack=allow_stack,
                            allow_rotation=allow_rotation,
                            center_geometric=center_geometric,
                            max_fuhren=int(max_fuhren),
                            use_bundles=use_bundles,
                            max_bundle_weight=max_bundle_weight,
                            bundle_spacer_height=bundle_spacer_height,
                            general_spacer_height=general_spacer_height,
                            same_height=same_height,
                            same_width=same_width,
                            same_quality=same_quality,
                            same_profile=same_profile,
                            label_attr=display_label_attr,
                            same_attrs=bundle_match_attrs,
                            bundle_order_flex_percent=float(effective_bundle_order_flex_percent),
                            prevent_wide_on_narrow=bool(prevent_wide_on_narrow),
                            min_support_width_ratio=float(min_support_width_percent) / 100.0,
                            max_unsupported_length_percent=float(max_unsupported_length_percent),
                            max_unsupported_side_percent=float(max_unsupported_side_percent),
                            wide_integrated_compare=bool(try_length_first_compare),
                            prefer_length_before_stack=bool(try_length_first_compare),
                            flexible_lane_compare=bool(flexible_lane_compare),
                            four_zone_compare=bool(four_zone_compare),
                            flexible_width_compare=bool(flexible_width_compare),
                            prefer_side_balance=bool(prefer_side_balance),
                            fuhre_split_attr=effective_fuhre_split_attr,
                            fill_remainder_next_group=bool(fill_remainder_next_group),
                            prefer_stable_option=bool(compact_transport_strategy),
                            enable_area_search=bool(enable_area_search),
                            prefer_support_quality=bool(prefer_support_quality),
                            enable_multilayer_compaction=bool(enable_multilayer_compaction),
                            avoid_unnecessary_overhang=bool(avoid_unnecessary_overhang),
                        )
                    alt_placements, alt_summary, alt_platforms, alt_log, alt_units = alternative
                    diagnostic_runs['alternative'] = alt_placements.attrs.get('loading_diagnostics')
                    longitudinal_diagnostic_report = alt_log[[
                        col for col in (
                            'Fuhre_Nr', 'Pritschen_Trenngruppe', 'Pritschen',
                            'Diagnose_Längsstapel'
                        ) if col in alt_log.columns
                    ]].copy() if alt_log is not None and not alt_log.empty else pd.DataFrame()
                    alt_fuhren = len(alt_log) if alt_log is not None else 0

                    def _unloaded_part_count(df: pd.DataFrame) -> int:
                        if df is None or df.empty or 'Pritsche' not in df.columns:
                            return 0
                        missing = df[df['Pritsche'].astype(str).eq('NICHT VERLADEN')]
                        if missing.empty:
                            return 0
                        return int(pd.to_numeric(missing['Anzahl_Bauteile'], errors='coerce').fillna(1).sum())

                    standard_unloaded = _unloaded_part_count(placements_df)
                    alternative_unloaded = _unloaded_part_count(alt_placements)
                    alt_errors = compute_loading_warnings(alt_placements, alt_platforms)
                    hard_error_types = {'Position', 'Länge', 'Breite', 'Höhe', 'Gewicht', 'Pritsche', 'Kollision'}
                    has_hard_errors = bool(
                        alt_errors is not None and not alt_errors.empty
                        and 'Typ' in alt_errors.columns
                        and alt_errors['Typ'].astype(str).isin(hard_error_types).any()
                    )
                    has_geometry_conflicts = bool(
                        alt_platforms is None or alt_platforms.empty or
                        (find_geometry_conflicts(alt_placements, alt_platforms) is not None
                         and not find_geometry_conflicts(alt_placements, alt_platforms).empty)
                    )
                    standard_platforms = len(platforms_used_df) if platforms_used_df is not None else 0
                    alternative_platforms = len(alt_platforms) if alt_platforms is not None else 0
                    alt_support_errors = (
                        _pinned_manual_support_chain_issues(alt_placements, alt_platforms)
                        if alt_platforms is not None and not alt_platforms.empty
                        else pd.DataFrame([{'Typ': 'Auflagekette'}])
                    )
                    alt_physical_conflicts = _pinned_manual_physical_conflicts(alt_placements)

                    # V135: auch bei gleicher Pritschenzahl darf eine tatsächlich
                    # geordnetere, vollständig geprüfte Längsverladung gewinnen.
                    # Original-Bauteile, WP-Gruppen und Fuhrenabfolge müssen gleich bleiben.
                    def _real_load_rows(df: pd.DataFrame) -> pd.DataFrame:
                        if df is None or df.empty or 'Typ' not in df.columns:
                            return pd.DataFrame()
                        real = df.loc[df['Typ'].apply(_is_real_load_type_value)].copy()
                        if 'Pritsche' in real.columns:
                            real = real.loc[real['Pritsche'].astype(str).ne('NICHT VERLADEN')]
                        return real

                    def _wp_group_signature(df: pd.DataFrame) -> List[tuple]:
                        """V136: originalgetreue PB-Reihenfolge, unabhängig von Bund-IDs
                        und davon, ob eine PB-Gruppe eine oder zwei Fuhren benötigt.

                        Beide Varianten verarbeiten dieselbe sortierte Bauteilliste
                        fortlaufend. Deshalb kann man die Anzahl Bauteile pro
                        zusammenhängender PB-Gruppe vergleichen, nicht die Zahl
                        der Pritschen oder die veränderlichen Verladeeinheit-IDs.
                        """
                        if df is None or df.empty or not {
                            'Pritschen_Trenngruppe', 'Bauteile',
                        }.issubset(df.columns):
                            return []
                        groups: List[tuple] = []
                        for _, row in df.iterrows():
                            group_key = (
                                str(row.get('Pritschen_Trennattribut', '') or ''),
                                str(row.get('Pritschen_Trenngruppe', '') or ''),
                            )
                            piece_count = int(safe_number(row.get('Bauteile'), 0.0))
                            if piece_count <= 0:
                                return []
                            if groups and groups[-1][:2] == group_key:
                                previous = groups[-1]
                                groups[-1] = (
                                    previous[0], previous[1], previous[2] + piece_count,
                                )
                            else:
                                groups.append((group_key[0], group_key[1], piece_count))
                        return groups

                    def _coordinates_signature(df: pd.DataFrame) -> List[tuple]:
                        real = _real_load_rows(df)
                        if real.empty:
                            return []
                        keys = ('Pritsche', 'Einheit_ID', 'X_mm', 'Y_mm', 'Z_mm',
                                'Länge_mm', 'Breite_mm', 'Höhe_mm')
                        tuples = []
                        for _, row in real.iterrows():
                            tuples.append(tuple(
                                round(safe_number(row.get(k), 0.0), 1)
                                if k.endswith('_mm') else str(row.get(k, ''))
                                for k in keys
                            ))
                        return sorted(tuples)

                    def _layout_scores(df: pd.DataFrame, decks: pd.DataFrame) -> Tuple[float, float, float]:
                        """Endplan: SP-Abweichung (Summe/Maximum) und X-Unruhe der kurzen Elemente."""
                        real = _real_load_rows(df)
                        if real.empty or decks is None or decks.empty:
                            return float('inf'), float('inf'), float('inf')
                        sp_total = 0.0
                        sp_worst = 0.0
                        alignment_error = 0.0
                        alignment_count = 0
                        for _, deck in decks.iterrows():
                            name = str(deck.get('Pritsche', ''))
                            on_deck = real.loc[real['Pritsche'].astype(str).eq(name)]
                            if on_deck.empty:
                                return float('inf'), float('inf'), float('inf')
                            sp = _load_center_of_gravity_values_for_platform(df, deck)
                            deviation = abs(safe_number(sp.get('Schwerpunkt_Abstand_X_mm'), 0.0))
                            sp_total += deviation
                            sp_worst = max(sp_worst, deviation)
                            deck_length = safe_number(deck.get('Länge_mm'), 0.0)
                            short = on_deck.loc[
                                pd.to_numeric(on_deck['Länge_mm'], errors='coerce')
                                < deck_length * 0.8
                            ]
                            x_centers = [
                                safe_number(row.get('X_mm')) + safe_number(row.get('Länge_mm')) / 2.0
                                for _, row in short.iterrows()
                            ]
                            if len(x_centers) < 3:
                                continue
                            # Zwei stabile X-Zentren; grosse unterschiedliche
                            # Versätze innerhalb der Stapel werden bestraft.
                            c1, c2 = min(x_centers), max(x_centers)
                            for _iteration in range(6):
                                g1 = [x for x in x_centers if abs(x - c1) <= abs(x - c2)]
                                g2 = [x for x in x_centers if abs(x - c1) > abs(x - c2)]
                                if not g1 or not g2:
                                    break
                                c1 = sum(g1) / len(g1)
                                c2 = sum(g2) / len(g2)
                            alignment_error += sum(min(abs(x - c1), abs(x - c2)) for x in x_centers)
                            alignment_count += len(x_centers)
                        return sp_total, sp_worst, (
                            alignment_error / alignment_count if alignment_count else 0.0
                        )

                    standard_wp_signature = _wp_group_signature(fuhren_log_df)
                    alternative_wp_signature = _wp_group_signature(alt_log)
                    same_wp_groups = (
                        bool(standard_wp_signature)
                        and standard_wp_signature == alternative_wp_signature
                    )
                    # Die Signatur umfasst sowohl die PB-Reihenfolge als auch
                    # die vollständige Anzahl Originalbauteile je Gruppe.
                    # Unterschiedliche Bund-/Einheit-IDs sind KEIN Verlust.
                    same_parts = same_wp_groups
                    alt_has_ordered_stacks = bool(
                        alt_log is not None and not alt_log.empty
                        and 'Diagnose_Längsstapel' in alt_log.columns
                        and alt_log['Diagnose_Längsstapel'].astype(str).str.contains(
                            r'(Zwei Längsstapel|Lange Brückenlagen|Flexible Verladung) übernommen',
                            regex=True,
                        ).any()
                    )
                    changed_geometry = (
                        _coordinates_signature(alt_placements) != _coordinates_signature(placements_df)
                    )
                    std_sp, std_worst, std_alignment = _layout_scores(
                        placements_df, platforms_used_df
                    )
                    alt_sp, alt_worst, alt_alignment = _layout_scores(
                        alt_placements, alt_platforms
                    )
                    fewer_platforms = (
                        alternative_platforms > 0 and alternative_platforms < standard_platforms
                    )
                    side_balance_gain = False
                    if bool(prefer_side_balance) and standard_platforms == alternative_platforms and alternative_platforms > 0:
                        try:
                            flex_module = _load_optional_flexible_variants()
                        except (ImportError, AttributeError):
                            flex_module = None
                        if flex_module is not None:
                            def balance_all(loads, decks):
                                return sum(
                                    flex_module.seitenbalance_kennzahl(loads, deck)
                                    for _, deck in decks.iterrows()
                                )
                            side_balance_gain = (
                                balance_all(alt_placements, alt_platforms) + 30.0
                                < balance_all(placements_df, platforms_used_df)
                                and alt_worst <= std_worst + 1.0
                                and alt_sp <= std_sp + 1.0
                            )
                    # Eine nachgewiesene Kurzteilbasis darf auch ohne SP-Gewinn
                    # gewinnen, wenn alle Pruefungen bestanden sind und die
                    # Ladehoehe klar sinkt. Keine Bevorzugung anderer Varianten.
                    alt_has_paired_base = bool(
                        alt_log is not None and not alt_log.empty
                        and 'Diagnose_Längsstapel' in alt_log.columns
                        and alt_log['Diagnose_Längsstapel'].astype(str).str.contains(
                            'kurze Basis hintereinander', regex=False
                        ).any()
                    )
                    def _max_load_height(df: pd.DataFrame) -> float:
                        real = _real_load_rows(df)
                        if real.empty:
                            return float('inf')
                        return float((
                            pd.to_numeric(real['Z_mm'], errors='coerce')
                            + pd.to_numeric(real['Höhe_mm'], errors='coerce')
                        ).max())
                    paired_base_height_gain = (
                        alt_has_paired_base
                        and _max_load_height(alt_placements) <= _max_load_height(placements_df) - 50.0
                    )
                    four_zone_gain = False
                    if bool(four_zone_compare) and alt_has_ordered_stacks:
                        try:
                            flex_eval = _load_optional_flexible_variants()
                            standard_pairs = sum(
                                flex_eval.laengspaare_je_seite(placements_df, deck)
                                for _, deck in platforms_used_df.iterrows()
                            )
                            alternative_pairs = sum(
                                flex_eval.laengspaare_je_seite(alt_placements, deck)
                                for _, deck in alt_platforms.iterrows()
                            )
                            standard_overhang = sum(
                                _loading_layout_quality(placements_df, deck)['overhang_mm']
                                for _, deck in platforms_used_df.iterrows()
                            )
                            alternative_overhang = sum(
                                _loading_layout_quality(alt_placements, deck)['overhang_mm']
                                for _, deck in alt_platforms.iterrows()
                            )
                            four_zone_gain = (
                                alternative_pairs > standard_pairs
                                and alternative_pairs >= 2
                                and _max_load_height(alt_placements) <= _max_load_height(placements_df) + 1.0
                                and alternative_overhang <= standard_overhang + 1.0
                            )
                        except (ImportError, AttributeError, ValueError):
                            four_zone_gain = False
                    same_platforms_better_layout = (
                        alternative_platforms > 0
                        and alternative_platforms == standard_platforms
                        and alt_fuhren == standard_fuhren
                        and same_parts
                        and same_wp_groups
                        and (alt_has_ordered_stacks or side_balance_gain)
                        and changed_geometry
                        and alt_worst <= std_worst + 150.0
                        and alt_sp <= std_sp + 50.0
                        and (
                            alt_sp <= std_sp - 40.0
                            or alt_alignment <= std_alignment - 40.0
                            or side_balance_gain
                            or paired_base_height_gain
                            or four_zone_gain
                        )
                    )
                    passed_safety = (
                        alt_fuhren > 0
                        and alt_fuhren <= standard_fuhren
                        and alternative_unloaded <= standard_unloaded
                        and same_parts
                        and same_wp_groups
                        and not has_hard_errors
                        and not has_geometry_conflicts
                        and alt_support_errors.empty
                        and alt_physical_conflicts.empty
                    )
                    if (try_length_first_compare and not use_bundles and effective_fuhre_split_attr in ('Aus', '', None)
                            and alternative_platforms == standard_platforms
                            and alt_fuhren == standard_fuhren and same_parts and changed_geometry):
                        # In unrestricted wide mode the balancing search can
                        # change a contiguous cut. Treat a substantially lower
                        # complete plan without additional warnings as an
                        # improvement even when the old tower was perfectly
                        # centred and was not called a longitudinal stack.
                        std_errors = compute_loading_warnings(placements_df, platforms_used_df)
                        from loading_weight_balance import imbalance as _wide_imbalance
                        def utilization_gap(plan, decks):
                            weights, limits = [], []
                            for _, deck in decks.iterrows():
                                weights.append(float(_real_load_rows(plan.loc[
                                    plan.Pritsche.eq(deck.Pritsche)]).Gewicht_kg.sum()))
                                limits.append(safe_number(deck.get('Max_Gewicht_kg')) -
                                              safe_number(deck.get('Eigengewicht_Pritsche_kg')))
                            return _wide_imbalance(weights, limits) if limits and min(limits)>0 else float('inf')
                        if (len(alt_errors) <= len(std_errors)
                                and utilization_gap(alt_placements, alt_platforms) <= utilization_gap(placements_df, platforms_used_df)+.03
                                and _max_load_height(alt_placements) <= _max_load_height(placements_df)-120.):
                            same_platforms_better_layout = True
                    if try_length_first_compare and same_platforms_better_layout:
                        from loading_area_search import _metrics as _wide_metrics
                        for _, std_deck in platforms_used_df.iterrows():
                            name = str(std_deck.Pritsche)
                            matching = alt_platforms.loc[alt_platforms.Pritsche.astype(str).eq(name)]
                            if matching.empty:
                                continue
                            old = _real_load_rows(placements_df.loc[placements_df.Pritsche.astype(str).eq(name)])
                            new = _real_load_rows(alt_placements.loc[alt_placements.Pritsche.astype(str).eq(name)])
                            if old.empty or new.empty:
                                continue
                            a, b = _wide_metrics(old, std_deck), _wide_metrics(new, matching.iloc[0])
                            if b['height'] > a['height'] + 1. or b['y'] > a['y'] + 1.:
                                same_platforms_better_layout = False
                                break
                    improved = passed_safety and (fewer_platforms or same_platforms_better_layout)
                    summary_prefix = (
                        f'Variantenvergleich: Standard {standard_fuhren} Fuhren / {standard_platforms} Pritschen, '
                        f'hintereinander {alt_fuhren} Fuhren / {alternative_platforms} Pritschen. '
                    )
                    if improved:
                        placements_df, summary_df, platforms_used_df, fuhren_log_df, plan_units_df = alternative
                        reason = (
                            'Weniger Pritschen'
                            if fewer_platforms
                            else 'Geordnete Stapel bei gleicher Pritschenzahl'
                        )
                        comparison_text = (
                            summary_prefix + f'Alternative übernommen: {reason}. '
                            f'SP-Abweichung über alle Pritschen {std_sp:.0f} → {alt_sp:.0f} mm; '
                            f'X-Stapelversatz {std_alignment:.0f} → {alt_alignment:.0f} mm.'
                        )
                    else:
                        comparison_text = (
                            summary_prefix +
                            'Standard beibehalten: keine nach allen Prüfungen bestätigte Verbesserung. '
                            f'SP-Abweichung {std_sp:.0f} / {alt_sp:.0f} mm; '
                            f'X-Stapelversatz {std_alignment:.0f} / {alt_alignment:.0f} mm.'
                        )

            if try_length_first_compare:
                longitudinal_diagnostic_report = fuhren_log_df[[
                    col for col in ('Fuhre_Nr', 'Pritschen_Trenngruppe', 'Fuhrenoption',
                                    'Pritschen', 'Diagnose_Längsstapel') if col in fuhren_log_df.columns
                ]].copy()
                comparison_text = (
                    f'Breite/mittige Verladung: {len(fuhren_log_df)} Fuhren / '
                    f'{len(platforms_used_df)} Pritschen. Alle freigegebenen Fuhrenoptionen '
                    'geprüft; bei gleicher Teilemenge werden weniger Pritschen bevorzugt.'
                    + (' Bundgewicht und vollständige Bunde zusätzlich optimiert.' if use_bundles else '')
                )
            st.session_state['automatic_loading_plan_v84'] = {
                'diagnostic_snapshot': diagnostic_snapshot,
                'diagnostic_runs': diagnostic_runs,
                'diagnostic_elapsed_seconds': time.perf_counter() - diagnostic_started,
                'longitudinal_diagnostic_report': (
                    longitudinal_diagnostic_report
                    if bool(try_length_first_compare or flexible_lane_compare or four_zone_compare or flexible_width_compare or prefer_side_balance) and 'longitudinal_diagnostic_report' in locals()
                    else pd.DataFrame()
                ),
                'signature': automatic_input_signature,
                'longitudinal_mode': str(longitudinal_mode),
                'bundle_layout_revision': BUNDLE_LAYOUT_REVISION,
                'wide_layout_revision': WIDE_LAYOUT_REVISION if try_length_first_compare else '',
                'dynamic_layered_report': dynamic_layered_report,
                'dynamic_rejections': (
                    placements_df.attrs.get('dynamic_rejections', [])
                    if dynamic_length_compare else []
                ),
                'placements': placements_df,
                'summary': summary_df,
                'platforms': platforms_used_df,
                'fuhren_log': fuhren_log_df,
                'units': plan_units_df,
                'comparison_text': comparison_text,
            }
        else:
            plan_is_stale = str(stored_plan.get('signature', '')) != automatic_input_signature
            placements_df = stored_plan.get('placements', pd.DataFrame()).copy()
            summary_df = stored_plan.get('summary', pd.DataFrame()).copy()
            platforms_used_df = stored_plan.get('platforms', pd.DataFrame()).copy()
            fuhren_log_df = stored_plan.get('fuhren_log', pd.DataFrame()).copy()
            plan_units_df = stored_plan.get('units', pd.DataFrame()).copy()
        # Ab hier arbeitet die App mit den tatsächlich je Pritschenblock gebildeten Verladeeinheiten.
        if plan_units_df is not None and not plan_units_df.empty:
            units_df = plan_units_df.copy()
    else:
        plan_units_df = units_df.copy()
        platforms_used_df = _build_manual_platforms_from_excel(pritschen_edit, manual_fuhrenoption, standards)
        placements_df = _build_manual_empty_placements_from_units(units_df)
        summary_df = recompute_summary_from_placements(placements_df, platforms_used_df) if not platforms_used_df.empty else pd.DataFrame()
        fuhren_log_df = pd.DataFrame([{
            'Fuhre_Nr': 1,
            'Fuhrenoption': manual_fuhrenoption,
            'Option_Rang': 1,
            'Pritschen': ', '.join(platforms_used_df['Pritsche'].astype(str).tolist()) if not platforms_used_df.empty else '',
            'Bauteile von': '',
            'Bauteile bis': '',
            'Bauteile Anzahl': 0,
            'Status': 'Manuell',
        }])

    if plan_is_stale:
        st.warning('Eingaben wurden geändert. Der angezeigte automatische Plan bleibt unverändert. Für eine neue Berechnung bitte „Verladung starten / neu berechnen“ drücken.')
    if verladeart == 'Automatisch':
        if dynamic_length_compare and use_bundles:
            saved = st.session_state.get('automatic_loading_plan_v84', {})
            if saved.get('bundle_layout_revision') != BUNDLE_LAYOUT_REVISION:
                st.warning('Dieser Plan wurde mit einer älteren Verladelogik berechnet. Bitte neu berechnen.')
        if try_length_first_compare and st.session_state.get('automatic_loading_plan_v84', {}).get('wide_layout_revision') != WIDE_LAYOUT_REVISION:
            st.warning('Dieser Plan wurde mit einer älteren Verladelogik berechnet. Bitte neu berechnen.')
        comparison_text_display = str(st.session_state.get('automatic_loading_plan_v84', {}).get('comparison_text', ''))
        if comparison_text_display:
            st.info(comparison_text_display)
        layered_rows = st.session_state.get('automatic_loading_plan_v84', {}).get('dynamic_layered_report', [])
        if dynamic_length_compare and layered_rows:
            st.caption('Lagenweise Optimierung der kurzen oberen Elemente:')
            st.dataframe(pd.DataFrame(layered_rows), hide_index=True, use_container_width=True)
        dynamic_diagnose = st.session_state.get('automatic_loading_plan_v84', {}).get('dynamic_rejections', [])
        if dynamic_length_compare and dynamic_diagnose:
            with st.expander('Dynamische Längsverladung – Ablehnungsgründe je Pritsche', expanded=True):
                st.caption('Nur verworfene Kandidaten aus der Blocksuche. '
                           'Die aktuell berechnete Verladung wird dadurch nicht verändert.')
                reasons_df = pd.DataFrame(dynamic_diagnose)
                st.dataframe(
                    reasons_df.sort_values(
                        ['Fuhrenoption', 'Pritsche', 'Bauteile im Versuch'],
                        ascending=[True, True, False]
                    ).head(120),
                    use_container_width=True, hide_index=True,
                )
        report = st.session_state.get('automatic_loading_plan_v84', {}).get('longitudinal_diagnostic_report')
        if isinstance(report, pd.DataFrame) and not report.empty:
            with st.expander('Diagnose Längsverladung – gewählte Fuhren und Zwischenprüfungen' if try_length_first_compare else 'Diagnose Längsverladung – warum wurde eine Stapelvariante verworfen?', expanded=False):
                if try_length_first_compare:
                    st.caption('Zeigt die tatsächlich gewählte Fuhrenoption und den Endplan je WP-Gruppe. Verworfene Suchversuche sind keine Fehler am Endplan.')
                else:
                    st.caption('Zeigt die wichtigsten Ablehnungsgründe je Fuhre und WP-Gruppe. Die Zahlen sind verworfene Positionsversuche, keine Fehler an einzelnen Bauteilen. Die Diagnose ändert den Verladeplan nicht.')
                st.dataframe(report, use_container_width=True, hide_index=True)

    if placements_df.attrs.get('Verdichtungsbudget_erreicht'):
        st.warning(
            'Die optionale Verdichtung hat ihr Zeitbudget erreicht. Weitere '
            'Verbesserungsversuche wurden beendet; nur vollständig geprüfte '
            'Anordnungen wurden übernommen. Der Plan kann dadurch weniger kompakt sein.'
        )

    # Manueller Planstand:
    # Die Automatik erzeugt den Vorschlag. Danach arbeiten Tabelle, Ansichten und Export
    # mit dem manuellen Planstand aus st.session_state, bis bewusst zurückgesetzt wird.
    manual_signature = f"{verladeart}|{manual_fuhrenoption}|" + _manual_plan_signature(placements_df)
    platform_signature = f"{verladeart}|{manual_fuhrenoption}|" + _manual_platform_signature(platforms_used_df)
    if (
        st.session_state.get('manual_plan_signature') != manual_signature
        or 'manual_placements_df' not in st.session_state
    ):
        st.session_state['manual_plan_signature'] = manual_signature
        manual_init = clean_placements_dataframe(placements_df)
        if 'Einlage_unten_mm' not in manual_init.columns:
            manual_init['Einlage_unten_mm'] = 0.0
        if 'Einlage_oben_mm' not in manual_init.columns:
            manual_init['Einlage_oben_mm'] = 0.0
        if 'Manuelle_Zone' not in manual_init.columns:
            manual_init['Manuelle_Zone'] = ''
        if 'Manuelle_Reihenfolge' not in manual_init.columns:
            manual_init['Manuelle_Reihenfolge'] = 0.0
        st.session_state['manual_placements_df'] = manual_init

    if (
        st.session_state.get('manual_platform_signature') != platform_signature
        or 'manual_platforms_df' not in st.session_state
    ):
        st.session_state['manual_platform_signature'] = platform_signature
        st.session_state['manual_platforms_df'] = _clean_manual_platforms_dataframe(platforms_used_df)

    accepted_pin = st.session_state.get('pinned_manual_active')
    if isinstance(accepted_pin, dict):
        # Accepted geometry remains authoritative even after input or mode changes.
        st.session_state['manual_placements_df'] = accepted_pin['placements_df'].copy(deep=True)
        st.session_state['manual_platforms_df'] = accepted_pin['platforms_df'].copy(deep=True)
        units_df = accepted_pin['units_df'].copy(deep=True)
        fuhren_log_df = accepted_pin['fuhren_log_df'].copy(deep=True)
    platforms_used_df = _clean_manual_platforms_dataframe(st.session_state['manual_platforms_df'])
    edited_placements_df = clean_placements_dataframe(st.session_state['manual_placements_df'])
    load_mask = edited_placements_df.get('Typ', pd.Series(dtype=str)).apply(_is_real_load_type_value)
    loaded_count = int((load_mask & (edited_placements_df['Pritsche'] != 'NICHT VERLADEN')).sum()) if not edited_placements_df.empty and 'Pritsche' in edited_placements_df.columns else 0
    not_loaded_count = int((edited_placements_df['Pritsche'] == 'NICHT VERLADEN').sum()) if not edited_placements_df.empty and 'Pritsche' in edited_placements_df.columns else 0
    fuhren_count = int(platforms_used_df['Fuhre_Nr'].nunique()) if platforms_used_df is not None and not platforms_used_df.empty and 'Fuhre_Nr' in platforms_used_df.columns else (int(fuhren_log_df['Fuhre_Nr'].nunique()) if not fuhren_log_df.empty else 0)

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric('Verladeeinheiten', int(load_mask.sum()) if not edited_placements_df.empty else len(units_df))
    col2.metric('Fuhren erzeugt', fuhren_count)
    col3.metric('Verladen', loaded_count)
    col4.metric('Nicht verladen', not_loaded_count)
    col5.metric('Pritschen genutzt', len(platforms_used_df) if not platforms_used_df.empty else 0)
    transverse_timbers = edited_placements_df[
        edited_placements_df.get('Einheit_ID', pd.Series(dtype=str)).astype(str).str.startswith('UBY_')
    ]
    if not transverse_timbers.empty:
        st.warning(
            f'Seitlicher Ausgleich erforderlich: {len(transverse_timbers)} Auflager sind '
            'für diesen Plan eingeplant und müssen beim Verladen eingesetzt werden. '
            'Positionen und Abmessungen stehen in den Auflagerzeilen und im Diagnosepaket. '
            'Das zusätzliche Holzgewicht ist nicht im Bauteilgewicht enthalten.'
        )

    manual_plan_ready = bool(st.session_state.get('manual_plan_ready_v84', False)) if verladeart == 'Manuell' else True
    if verladeart == 'Manuell' and not manual_plan_ready:
        # Turbo-Manuell: während dem Anklicken nur Zuordnung anzeigen, keine schwere Zwischenberechnung.
        edited_summary_df = recompute_summary_from_placements(edited_placements_df, platforms_used_df) if not platforms_used_df.empty else summary_df
        warnings_plan_df = pd.DataFrame()
        display_placements_df = edited_placements_df.copy()
    else:
        edited_summary_df = recompute_summary_from_placements(edited_placements_df, platforms_used_df) if not platforms_used_df.empty else summary_df
        warnings_plan_df = compute_loading_warnings(edited_placements_df, platforms_used_df)
        display_placements_df, underbau_warnings_df = add_underbau_rows_to_placements(
            edited_placements_df,
            platforms_used_df,
            min_support_ratio=float(min_support_ratio),
            min_underbau_height=float(min_underbau_height),
            enabled=bool(underbau_enabled),
            draw_underbau_rows=bool(draw_underbau_rows),
        )
        if underbau_warnings_df is not None and not underbau_warnings_df.empty:
            warnings_plan_df = pd.concat([warnings_plan_df, underbau_warnings_df], ignore_index=True, sort=False) if not warnings_plan_df.empty else underbau_warnings_df

    tab0, tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs(['Kontrolle vor PDF', 'Verladeeinheiten', 'Fuhrenübersicht', 'Manuelle Verladung', 'Ladeplan BSD', 'Warnungen', 'Ansichten', 'Excel Export'])


    with tab0:
        st.subheader('Kontrollansicht vor PDF / BSD')
        st.caption('Diese Tabellen sind bewusst vor dem PDF platziert. Erst wenn Bauteile, Bunde, Pritschen-Zuteilung und Lagenplan logisch stimmen, sollte der PDF-Plan als verbindlich betrachtet werden.')

        bundle_control_df = build_control_bundle_table(units_df)
        assignment_control_df = build_control_assignment_table(edited_placements_df, platforms_used_df)
        layer_control_df = build_control_layer_table(edited_placements_df, platforms_used_df)
        control_issue_df = build_control_issue_table(bundle_control_df, assignment_control_df, layer_control_df)

        st.markdown('**1. Bauteile sortiert / Attribute komplett**')
        st.caption('Hier werden bewusst alle verfügbaren Attribute angezeigt, wie bei „Bauteile anzeigen“. Zusätzlich sichtbar: Verladegruppen-Spalten, falls in 6b gebildet.')
        st.dataframe(sorted_parts_for_loading, use_container_width=True, hide_index=True)

        st.markdown('**2. Bunde / Verladeeinheiten gebildet**')
        st.dataframe(bundle_control_df, use_container_width=True, hide_index=True)

        st.markdown('**3. Pritschen-Zuteilung / Nummernbereiche**')
        if assignment_control_df.empty:
            st.warning('Noch keine Pritschen-Zuteilung vorhanden.')
        else:
            st.dataframe(assignment_control_df, use_container_width=True, hide_index=True)

        st.markdown('**4. Lagenplan je Pritsche**')
        if layer_control_df.empty:
            st.warning('Noch kein Lagenplan vorhanden.')
        else:
            platform_names = layer_control_df['Pritsche'].astype(str).drop_duplicates().tolist()
            selected_control_platform = st.selectbox('Pritsche für Kontroll-Lagenplan', platform_names, key='control_layer_platform')
            st.dataframe(
                layer_control_df[layer_control_df['Pritsche'].astype(str) == selected_control_platform],
                use_container_width=True,
                hide_index=True,
            )

        st.markdown('**5. Prüfpunkte**')
        if control_issue_df.empty:
            st.success('Kontrolltabellen zeigen keine offensichtlichen Rücksprünge oder Lagenrichtungsfehler.')
        else:
            st.warning('Es gibt Punkte, die vor dem PDF geprüft werden sollten.')
            st.dataframe(control_issue_df, use_container_width=True, hide_index=True)

    with tab1:
        st.dataframe(units_df, use_container_width=True, hide_index=True)
        warnings_df = units_df[units_df['Warnung'] != ''] if not units_df.empty and 'Warnung' in units_df.columns else pd.DataFrame()
        if not warnings_df.empty:
            st.warning('Einige Verladeeinheiten überschreiten das definierte Bundgewicht.')
            st.dataframe(warnings_df, use_container_width=True, hide_index=True)

    with tab2:
        if not fuhren_log_df.empty:
            st.dataframe(fuhren_log_df, use_container_width=True, hide_index=True)
        else:
            st.warning('Es wurde keine Fuhre erzeugt.')
        st.markdown('**Pritschen-Zusammenfassung**')
        st.dataframe(edited_summary_df, use_container_width=True, hide_index=True)


        with st.expander('V116: einzelne Fuhre / Pritsche neu berechnen', expanded=False):
            st.caption('Damit kannst du z. B. nur F05/F07 mit eigenen Auflage-/Überhangwerten neu testen. Bestehende Fuhren werden nicht automatisch verändert. Eine zusätzliche Fuhre wird nur nach ausdrücklicher Freigabe vorbereitet.')
            if pin_active:
                st.info('Selektive Änderungen sind bei fixiertem Längspaar gesperrt. Zuerst die Fixierung lösen.')
            elif verladeart != 'Automatisch':
                st.info('Diese selektive Neuberechnung ist für die automatische Verladung gedacht. Im manuellen Modus bitte über „Manuelle Verladung“ arbeiten.')
            elif platforms_used_df is None or platforms_used_df.empty or edited_placements_df is None or edited_placements_df.empty:
                st.info('Keine berechnete Pritsche vorhanden.')
            else:
                selectable_platforms = platforms_used_df['Pritsche'].astype(str).tolist()
                recalc_platform = st.selectbox('Welche Fuhre / Pritsche neu rechnen?', selectable_platforms, key='v113_recalc_platform')
                p_match = platforms_used_df[platforms_used_df['Pritsche'].astype(str).eq(str(recalc_platform))]
                if p_match.empty:
                    st.warning('Pritsche nicht gefunden.')
                else:
                    p_row = p_match.iloc[0].copy()
                    helper_types_v113 = {'Unterbau', 'Kantholz', 'Bundeinlage', 'Einlage', 'Lagenholz'}
                    p_units = edited_placements_df[
                        edited_placements_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(recalc_platform))
                        & ~edited_placements_df.get('Typ', pd.Series(dtype=str)).astype(str).isin(helper_types_v113)
                    ].copy()
                    target_ids = p_units.get('Einheit_ID', pd.Series(dtype=str)).dropna().astype(str).drop_duplicates().tolist()
                    target_units = units_df[units_df.get('Einheit_ID', pd.Series(dtype=str)).astype(str).isin(target_ids)].copy() if target_ids else pd.DataFrame()
                    # V124: Die selektive Neuberechnung nutzt die Hauptlogik und übernimmt standardmässig
                    # die Reihenfolge aus der bestehenden Fuhre. Dadurch laufen
                    # Verladereihenfolge/Sortierung nicht unbemerkt anders als im
                    # Grundplan.
                    if target_ids and not target_units.empty:
                        order_map_v116 = {str(eid): i for i, eid in enumerate(target_ids)}
                        target_units['_V116_Fuhre_Order'] = target_units.get('Einheit_ID', pd.Series(dtype=str)).astype(str).map(order_map_v116).fillna(999999).astype(int)
                        target_units = target_units.sort_values('_V116_Fuhre_Order', kind='stable').drop(columns=['_V116_Fuhre_Order'])
                    if target_units.empty:
                        st.warning('Für diese Pritsche wurden keine Verladeeinheiten gefunden.')
                    else:
                        st.write(f'Neu berechnet werden {len(target_units)} Verladeeinheiten aus {recalc_platform}.')
                        recalc_inherit_stability = st.checkbox(
                            'Stabilitätswerte aus Punkt 7 übernehmen',
                            value=True,
                            key='v128_recalc_inherit_stability',
                        )
                        if recalc_inherit_stability:
                            recalc_stability_mode = str(stability_mode)
                            recalc_min_support = int(min_support_width_percent)
                            recalc_max_free_length = int(max_unsupported_length_percent)
                            recalc_max_free_side = int(max_unsupported_side_percent)
                            recalc_prevent_support = bool(prevent_wide_on_narrow)
                            recalc_consider_supports = bool(consider_generated_supports)
                            recalc_support_mode = str(support_planning_mode)
                            recalc_prefer_support_quality = bool(prefer_support_quality)
                            st.caption(
                                f'{recalc_stability_mode}: {recalc_min_support} % Auflage, '
                                'beste vorhandene Auflage wird bevorzugt; keine zusätzliche harte Überhanggrenze.'
                            )
                        else:
                            rm1, rm2, rm3, rm4 = st.columns(4)
                            recalc_stability_mode = rm1.selectbox(
                                'Stabilitätsmodus nur diese Fuhre',
                                ['Kompakt', 'Ausgewogen', 'Sicher', 'Benutzerdefiniert'],
                                index=1,
                                key='v128_recalc_stability_mode',
                            )
                            if recalc_stability_mode == 'Benutzerdefiniert':
                                recalc_min_support = rm2.number_input(
                                    'Mindestauflage diese Fuhre %', min_value=0, max_value=100,
                                    value=int(min_support_width_percent), step=5, key='v128_recalc_min_support',
                                )
                                recalc_max_free_length = rm3.number_input(
                                    'Max. freier Überhang Länge %', min_value=0, max_value=100,
                                    value=int(max_unsupported_length_percent), step=5, key='v128_recalc_free_length_percent',
                                )
                                recalc_max_free_side = rm4.number_input(
                                    'Max. freier Überhang seitlich %', min_value=0, max_value=100,
                                    value=int(max_unsupported_side_percent), step=5, key='v128_recalc_free_side_percent',
                                )
                            else:
                                recalc_preset = stability_presets[recalc_stability_mode]
                                recalc_min_support = int(recalc_preset['support'])
                                recalc_max_free_length = int(recalc_preset['free_length_percent'])
                                recalc_max_free_side = int(recalc_preset['free_side_percent'])
                                rm2.metric('Mindestauflage', f'{recalc_min_support} %')
                                rm3.metric('Harte Überhanggrenze Länge', 'Aus')
                                rm4.metric('Harte Überhanggrenze seitlich', 'Aus')
                            rs1, rs2, rs3, rs4 = st.columns(4)
                            recalc_prevent_support = rs1.checkbox(
                                'Ungenügende Auflage verhindern', value=bool(prevent_wide_on_narrow),
                                key='v128_recalc_prevent_support',
                            )
                            recalc_consider_supports = rs2.checkbox(
                                'Auflager automatisch ergänzen', value=bool(consider_generated_supports),
                                key='v128_recalc_consider_supports',
                            )
                            recalc_support_mode = rs3.selectbox(
                                'Strenge der Auflager',
                                ['Nur notwendige Auflager', 'Sicherheitsorientiert (mind. 50 %)'],
                                index=1 if 'Sicherheitsorientiert' in str(support_planning_mode) else 0,
                                key='v128_recalc_support_mode',
                            )
                            recalc_prefer_support_quality = rs4.checkbox(
                                'Beste Auflage bevorzugen', value=bool(prefer_support_quality),
                                key='v128_recalc_prefer_support_quality',
                            )

                        rc1, rc2, rc3 = st.columns(3)
                        recalc_max_height = rc1.number_input(
                            'Max. Ladehöhe nur diese Fuhre mm',
                            min_value=100.0,
                            max_value=5000.0,
                            value=float(safe_number(p_row.get('Max_Höhe_mm'), safe_number(standards.get('Max_Höhe_mm'), 2800.0))),
                            step=20.0,
                            key='v114_recalc_max_height',
                        )
                        recalc_allow_beside = rc2.checkbox('nebeneinander erlauben', value=bool(allow_beside), key='v114_recalc_beside')
                        recalc_allow_stack = rc3.checkbox('stapeln erlauben', value=bool(allow_stack), key='v114_recalc_stack')
                        oc1, oc2 = st.columns(2)
                        recalc_prefer_length = oc1.checkbox(
                            'zuerst hintereinander versuchen',
                            value=True,
                            key='v114_recalc_prefer_length',
                        )
                        oc2.caption('Neue Zusatzfuhre wird weiterhin nur nach deiner Bestätigung erzeugt.')
                        target_has_bundles = bool(
                            'Typ' in target_units.columns
                            and target_units['Typ'].astype(str).eq('Bund').any()
                        )
                        rr1, rr2, rr3, rr4 = st.columns(4)
                        recalc_keep_order = rr1.checkbox('Verladereihenfolge der gewählten Fuhre übernehmen', value=True, key='v116_recalc_keep_order')
                        recalc_bundle_order_flex = rr2.number_input(
                            'Bund-Reihenfolge lockern %',
                            min_value=0,
                            max_value=100,
                            value=int(effective_bundle_order_flex_percent) if target_has_bundles else 0,
                            step=5,
                            disabled=not target_has_bundles,
                            key='v128_recalc_bundle_flex',
                            help='Wirkt nur, wenn auf dieser Pritsche echte Bunde vorhanden sind.',
                        )
                        effective_recalc_bundle_flex = float(recalc_bundle_order_flex) if target_has_bundles else 0.0
                        recalc_keep_sort_hint = rr3.checkbox('Grundsortierung / Gruppen als Hinweis anzeigen', value=True, key='v116_recalc_sort_hint')
                        recalc_check_center = rr4.checkbox('Ladungsmittelpunkt prüfen', value=True, key='v116_recalc_center_check')
                        recalc_multilayer_compaction = st.checkbox(
                            'Optionale Mehrlagen-Verdichtung versuchen',
                            value=bool(enable_multilayer_compaction),
                            key='v116_recalc_multilayer_compaction',
                            help='Verschiebt passende Einzelteile oder vollständige Bunde und übernimmt eine Variante nur nach Höhen-, Auflage-, Kollisions-, Entlade- und Schwerpunktprüfung.',
                        )
                        recalc_avoid_unnecessary_overhang = st.checkbox(
                            'Unnötigen Überhang bei überwiegend pritschenkürzeren Elementen vermeiden',
                            value=bool(avoid_unnecessary_overhang),
                            key='v116_recalc_avoid_unnecessary_overhang',
                            help='Kurze Lagen bleiben innerhalb der Pritsche; längere Elemente behalten ihren notwendigen Überhang.',
                        )
                        if recalc_keep_sort_hint:
                            st.caption('V124: Vorschau nutzt dieselbe Hauptlogik/Nachlogik wie die normale Verladung, aber nur für diese Fuhre. Globale Fuhren davor/danach bleiben fix.')

                        def _v113_preview_for_units(local_units: pd.DataFrame, local_platform: pd.Series, suffix: str = '') -> Tuple[pd.DataFrame, pd.DataFrame]:
                            local_platform = local_platform.copy()
                            local_platform['Max_Höhe_mm'] = float(recalc_max_height)
                            local_platform['Breite_Bund_auf_schmal_verhindern'] = bool(recalc_prevent_support)
                            local_platform['Mindest_Stützbreite_%'] = float(recalc_min_support)
                            local_platform['Auflager_bei_Verladeplanung_beruecksichtigen'] = bool(recalc_consider_supports)
                            local_platform['Auflager_Strenge'] = str(recalc_support_mode)
                            local_platform_df = pd.DataFrame([local_platform])
                            preview_placements_raw, preview_summary_raw = create_loading_plan(
                                local_units.reset_index(drop=True),
                                local_platform_df.reset_index(drop=True),
                                base_wood_height=float(base_wood_height),
                                layer_spacer_height=float(bundle_spacer_height),
                                gap_length=float(gap_length),
                                allow_beside=bool(recalc_allow_beside),
                                allow_stack=bool(recalc_allow_stack),
                                allow_rotation=bool(allow_rotation),
                                bundle_order_flex_percent=float(effective_recalc_bundle_flex),
                                prevent_wide_on_narrow=bool(recalc_prevent_support),
                                min_support_width_ratio=float(recalc_min_support) / 100.0,
                                max_unsupported_length_percent=float(recalc_max_free_length),
                                max_unsupported_side_percent=float(recalc_max_free_side),
                                prefer_length_before_stack=bool(recalc_prefer_length),
                                prefer_support_quality=bool(recalc_prefer_support_quality),
                            )
                            # V124: selektive Neuberechnung benutzt jetzt dieselbe
                            # Nachlogik wie die Hauptverladung. Kein hinten-bündiges
                            # Ersatzschema mehr und kein Überhang als tragende Fläche.
                            return apply_main_loading_postprocess(
                                preview_placements_raw,
                                preview_summary_raw,
                                local_platform_df.reset_index(drop=True),
                                gap_mm=float(gap_length),
                                center_geometric=True,
                                wide_integrated_compare=bool(try_length_first_compare),
                                enable_area_search=bool(enable_area_search and recalc_allow_beside),
                                area_allow_stack=bool(recalc_allow_stack),
                                area_prefer_support_quality=bool(recalc_prefer_support_quality),
                                enable_multilayer_compaction=bool(recalc_multilayer_compaction),
                                bundles_only_compaction=bool(target_has_bundles),
                                avoid_unnecessary_overhang=bool(recalc_avoid_unnecessary_overhang),
                            )

                        if st.button('Vorschau neu berechnen', key='v113_recalc_preview_button'):
                            preview_p = p_row.copy()
                            preview_units = target_units.copy()
                            if not bool(recalc_keep_order) and 'Einheit_ID' in preview_units.columns:
                                preview_units = preview_units.sort_values('Einheit_ID', kind='stable')
                            preview_p['Max_Höhe_mm'] = float(recalc_max_height)
                            preview_p['Breite_Bund_auf_schmal_verhindern'] = bool(recalc_prevent_support)
                            preview_p['Mindest_Stützbreite_%'] = float(recalc_min_support)
                            preview_p['Max_freier_Überhang_Länge_%'] = float(recalc_max_free_length)
                            preview_p['Max_freier_Überhang_seitlich_%'] = float(recalc_max_free_side)
                            preview_p['Auflager_bei_Verladeplanung_beruecksichtigen'] = bool(recalc_consider_supports)
                            preview_p['Auflager_Strenge'] = str(recalc_support_mode)
                            preview_p['Beste_Auflage_bevorzugen'] = bool(recalc_prefer_support_quality)
                            preview_p['Zuerst_hintereinander_versuchen'] = bool(recalc_prefer_length)
                            preview_placements, preview_summary = _v113_preview_for_units(preview_units, preview_p)
                            st.session_state['v113_recalc_preview'] = {
                                'platform': str(recalc_platform),
                                'target_ids': target_ids,
                                'placements': preview_placements,
                                'summary': preview_summary,
                                'platform_row': preview_p,
                            }

                        preview = st.session_state.get('v113_recalc_preview')
                        if isinstance(preview, dict) and preview.get('platform') == str(recalc_platform):
                            preview_placements = clean_placements_dataframe(preview.get('placements', pd.DataFrame()))
                            preview_summary = preview.get('summary', pd.DataFrame())
                            preview_platform_row = preview.get('platform_row', p_row).copy()
                            loaded_preview = preview_placements[preview_placements.get('Pritsche', pd.Series(dtype=str)).astype(str).ne('NICHT VERLADEN')].copy() if not preview_placements.empty else pd.DataFrame()
                            rest_preview = preview_placements[preview_placements.get('Pritsche', pd.Series(dtype=str)).astype(str).eq('NICHT VERLADEN')].copy() if not preview_placements.empty else pd.DataFrame()
                            st.markdown('**Vorschau Ergebnis**')
                            if preview_placements.attrs.get('Verdichtungsbudget_erreicht'):
                                st.warning(
                                    'Die optionale Verdichtung hat ihr Zeitbudget erreicht. '
                                    'Nur vollständig geprüfte Anordnungen wurden übernommen; '
                                    'die Vorschau kann weniger kompakt sein.'
                                )
                            if preview_summary is not None and not preview_summary.empty:
                                st.dataframe(preview_summary, use_container_width=True, hide_index=True)
                            if recalc_check_center and not loaded_preview.empty:
                                center_metrics = _pdf_selective_recalc_center_metrics(loaded_preview, preview_platform_row)
                                if center_metrics:
                                    st.caption(
                                        f"Ladungsmittelpunkt: Abweichung zur Pritschenmitte {center_metrics.get('Abweichung_zur_Pritschenmitte_mm', 0):.0f} mm, "
                                        f"Überhang hinten {center_metrics.get('Überhang_hinten_mm', 0):.0f} mm, "
                                        f"Überhang vorne {center_metrics.get('Überhang_vorne_mm', 0):.0f} mm."
                                    )
                            if not loaded_preview.empty:
                                st.markdown('**Visuelle Kontrolle: bisherige Verladung / neue Vorschau**')
                                st.caption(
                                    'Links steht die bisherige Position der gewählten Pritsche, '
                                    'rechts die neu berechnete Position. Die übrigen Fuhren bleiben unverändert.'
                                )
                                preview_platform_df = pd.DataFrame([preview_platform_row])
                                preview_platform_name = str(preview_platform_row.get('Pritsche', recalc_platform))
                                original_platform_rows = edited_placements_df[
                                    edited_placements_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(recalc_platform))
                                ].copy()
                                for view_title, view_name in [
                                    ('Seitenansicht', 'side'),
                                    ('Rückansicht', 'back'),
                                    ('Draufsicht', 'top'),
                                    ('Vorderansicht', 'front'),
                                ]:
                                    view_left, view_right = st.columns(2)
                                    with view_left:
                                        st.caption(f'Bisherige Verladung – {view_title}')
                                        st.plotly_chart(
                                            draw_loading_view(
                                                original_platform_rows,
                                                platforms_used_df,
                                                str(recalc_platform),
                                                view_name,
                                            ),
                                            use_container_width=True,
                                            key=f'v116_before_{view_name}_{recalc_platform}',
                                        )
                                    with view_right:
                                        st.caption(f'Neue Vorschau – {view_title}')
                                        st.plotly_chart(
                                            draw_loading_view(
                                                preview_placements,
                                                preview_platform_df,
                                                preview_platform_name,
                                                view_name,
                                            ),
                                            use_container_width=True,
                                            key=f'v116_after_{view_name}_{recalc_platform}',
                                        )
                            if not rest_preview.empty:
                                st.warning(f'{len(rest_preview)} Verladeeinheiten passen mit diesen Werten nicht auf {recalc_platform}. Es wird keine zusätzliche Fuhre automatisch erzeugt.')
                                st.dataframe(rest_preview[['Einheit_ID', 'Bauteile', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg']], use_container_width=True, hide_index=True)
                                allow_extra_trip = st.checkbox('Ja, zusätzliche Fuhre/Pritsche für Rest erlauben', value=False, key='v113_allow_extra_trip')
                                if allow_extra_trip and st.button('Rest als zusätzliche Fuhre vorbereiten und übernehmen', key='v113_apply_with_extra'):
                                    next_nums = platforms_used_df.get('Pritsche', pd.Series(dtype=str)).astype(str).str.extract(r'^F(\d+)')[0].dropna().astype(int)
                                    next_f = int(next_nums.max() + 1) if not next_nums.empty else 1
                                    base_name = str(preview_platform_row.get('Pritschenname') or re.sub(r'^F\d+\s+', '', str(recalc_platform))).strip() or 'Pritsche'
                                    extra_p = preview_platform_row.copy()
                                    extra_p['Fuhre_Nr'] = next_f
                                    extra_p['Pritsche'] = f'F{next_f:02d} {base_name}'
                                    extra_p['Pritschenname'] = base_name
                                    rest_ids = rest_preview.get('Einheit_ID', pd.Series(dtype=str)).dropna().astype(str).tolist()
                                    rest_units = target_units[target_units.get('Einheit_ID', pd.Series(dtype=str)).astype(str).isin(rest_ids)].copy()
                                    extra_placements, extra_summary = _v113_preview_for_units(rest_units, extra_p)
                                    extra_rest = extra_placements[extra_placements.get('Pritsche', pd.Series(dtype=str)).astype(str).eq('NICHT VERLADEN')].copy() if not extra_placements.empty else pd.DataFrame()
                                    if not extra_rest.empty:
                                        st.error('Auch mit zusätzlicher Fuhre passen nicht alle Restteile. Es wurde nichts übernommen.')
                                        st.dataframe(extra_rest[['Einheit_ID', 'Bauteile', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg']], use_container_width=True, hide_index=True)
                                    else:
                                        keep_df = edited_placements_df[~edited_placements_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(recalc_platform))].copy()
                                        new_plan = pd.concat([keep_df, loaded_preview, extra_placements], ignore_index=True, sort=False)
                                        st.session_state['manual_placements_df'] = clean_placements_dataframe(new_plan)
                                        new_platforms = platforms_used_df.copy()
                                        for col in preview_platform_row.index:
                                            if col in new_platforms.columns:
                                                new_platforms.loc[new_platforms['Pritsche'].astype(str).eq(str(recalc_platform)), col] = preview_platform_row[col]
                                        new_platforms = pd.concat([new_platforms, pd.DataFrame([extra_p])], ignore_index=True, sort=False)
                                        st.session_state['manual_platforms_df'] = _clean_manual_platforms_dataframe(new_platforms)
                                        st.session_state.pop('v113_recalc_preview', None)
                                        st.success('Selektive Neuberechnung übernommen, zusätzliche Fuhre wurde erst nach Freigabe erzeugt.')
                                        st.rerun()
                            else:
                                st.success('Alle Einheiten passen in der Vorschau auf die gewählte Pritsche.')
                                if st.button('Vorschau für diese Pritsche übernehmen', key='v113_apply_same_platform'):
                                    keep_df = edited_placements_df[~edited_placements_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(recalc_platform))].copy()
                                    new_plan = pd.concat([keep_df, loaded_preview], ignore_index=True, sort=False)
                                    st.session_state['manual_placements_df'] = clean_placements_dataframe(new_plan)
                                    new_platforms = platforms_used_df.copy()
                                    for col in preview_platform_row.index:
                                        if col in new_platforms.columns:
                                            new_platforms.loc[new_platforms['Pritsche'].astype(str).eq(str(recalc_platform)), col] = preview_platform_row[col]
                                    st.session_state['manual_platforms_df'] = _clean_manual_platforms_dataframe(new_platforms)
                                    st.session_state.pop('v113_recalc_preview', None)
                                    st.success('Selektive Neuberechnung übernommen.')
                                    st.rerun()

    with tab3:
        from pinned_manual_ui import render_pinned_manual_replanning
        pinned_settings = {
            'allow_beside': allow_beside, 'allow_stack': allow_stack,
            'allow_rotation': allow_rotation, 'center_geometric': center_geometric,
            'max_fuhren': int(max_fuhren), 'use_bundles': use_bundles,
            'max_bundle_weight': max_bundle_weight,
            'bundle_spacer_height': bundle_spacer_height,
            'general_spacer_height': general_spacer_height,
            'same_height': same_height, 'same_width': same_width,
            'same_quality': same_quality, 'same_profile': same_profile,
            'label_attr': display_label_attr, 'same_attrs': bundle_match_attrs,
            'bundle_order_flex_percent': float(effective_bundle_order_flex_percent),
            'prevent_wide_on_narrow': bool(prevent_wide_on_narrow),
            'min_support_width_ratio': float(min_support_width_percent) / 100.0,
            'max_unsupported_length_percent': float(max_unsupported_length_percent),
            'max_unsupported_side_percent': float(max_unsupported_side_percent),
            'fuhre_split_attr': effective_fuhre_split_attr,
            'fill_remainder_next_group': bool(fill_remainder_next_group),
            'prefer_stable_option': bool(compact_transport_strategy),
            'enable_area_search': bool(enable_area_search),
            'prefer_support_quality': bool(prefer_support_quality),
            'enable_multilayer_compaction': bool(enable_multilayer_compaction),
            'avoid_unnecessary_overhang': bool(avoid_unnecessary_overhang),
            'standards_signature': _loading_dataframe_signature(pd.DataFrame([standards])),
        }
        render_pinned_manual_replanning(
            edited_placements_df, platforms_used_df, sorted_parts_for_loading,
            options_edit, pritschen_edit, standards, pinned_settings,
            validate_pair=_manual_validate_pinned_longitudinal_pair,
            preview_plan=_preview_pinned_manual_replan,
            apply_plan=_apply_pinned_manual_replan,
            draw_view=draw_loading_view, is_real_load=_is_real_load_type_value,
        )
        if pin_active:
            st.info('Die bestätigten Fixierungen schützen Einzelpositionen, Paare und ihre Auflager. '
                    'Weitere Fixierungen können ergänzt werden; andere Planänderungen bleiben gesperrt.')
            st.dataframe(edited_placements_df, use_container_width=True, hide_index=True)
        elif verladeart == 'Automatisch':
            st.markdown('**Automatik-Modus**')
            st.info('Automatik ist aktiv. Manuelle Zonenverladung ist nur aktiv, wenn oben „Manuell“ gewählt wird.')
            st.dataframe(edited_placements_df, use_container_width=True, hide_index=True)
        else:
            st.markdown('**Manuelle Verladung – Zonenplan**')
            st.caption('Du setzt nur die Zone. Die App berechnet X/Y/Z und die Lagen automatisch nach Standardlogik.')

            manual_df = clean_placements_dataframe(st.session_state.get('manual_placements_df', edited_placements_df))
            for col, default in {
                'Einlage_unten_mm': 0.0,
                'Einlage_oben_mm': 0.0,
                'Manuelle_Zone': '',
                'Manuelle_Reihenfolge': 0.0,
                'Manuelle_Position': '',
            }.items():
                if col not in manual_df.columns:
                    manual_df[col] = default

            platforms_used_df = _clean_manual_platforms_dataframe(st.session_state.get('manual_platforms_df', platforms_used_df))
            platforms_used_df = _manual_update_platform_statuses(platforms_used_df, manual_df)
            st.session_state['manual_platforms_df'] = platforms_used_df
            platform_names = platforms_used_df['Pritsche'].astype(str).tolist() if platforms_used_df is not None and not platforms_used_df.empty else []
            if not platform_names:
                st.warning('Keine Pritsche für manuelle Verladung vorhanden.')
            else:
                top1, top2, top3 = st.columns([1.2, 0.7, 0.6])
                selected_manual_platform = top1.selectbox('Pritsche', platform_names, key='manual_zone_platform_v84')
                if top2.button('Neue Pritsche starten', key='manual_start_next_platform_v84'):
                    platforms_used_df = _manual_start_next_fuhre(platforms_used_df)
                    st.session_state['manual_platforms_df'] = platforms_used_df
                    st.session_state['manual_plan_ready_v84'] = False
                    st.rerun()
                if top3.button('Reset', key='manual_zone_reset_v84'):
                    manual_init = clean_placements_dataframe(placements_df)
                    manual_init['Einlage_unten_mm'] = 0.0
                    manual_init['Einlage_oben_mm'] = 0.0
                    manual_init['Manuelle_Zone'] = ''
                    manual_init['Manuelle_Reihenfolge'] = 0.0
                    st.session_state['manual_placements_df'] = manual_init
                    st.session_state['manual_plan_ready_v84'] = False
                    st.session_state['manual_platforms_df'] = _clean_manual_platforms_dataframe(platforms_used_df)
                    st.rerun()

                selected_platform_row = _manual_platform_row(platforms_used_df, selected_manual_platform)
                default_spacer = safe_number(selected_platform_row.get('Einlage_zwischen_Lagen_mm'), 0.0) if selected_platform_row is not None else 40.0
                platform_status = _manual_get_platform_status(platforms_used_df, selected_manual_platform)
                s1, s2, s3 = st.columns([1.0, 0.7, 0.7])
                s1.info(f'Status Pritsche: {platform_status}')
                if s2.button('Pritsche abschliessen', key='manual_close_platform_v84', disabled=(platform_status == 'Abgeschlossen')):
                    platforms_used_df = _manual_set_platform_status(platforms_used_df, selected_manual_platform, 'Abgeschlossen')
                    st.session_state['manual_platforms_df'] = platforms_used_df
                    st.rerun()
                if s3.button('Pritsche wieder öffnen', key='manual_open_platform_v84', disabled=(platform_status != 'Abgeschlossen')):
                    platforms_used_df = _manual_set_platform_status(platforms_used_df, selected_manual_platform, 'In Bearbeitung')
                    st.session_state['manual_platforms_df'] = platforms_used_df
                    st.rerun()
                platform_locked = platform_status == 'Abgeschlossen'

                with st.expander('Kleine Pritschenübersicht', expanded=False):
                    overview_df = _manual_small_platform_overview(platforms_used_df, manual_df)
                    if overview_df.empty:
                        st.info('Noch keine Pritschenübersicht vorhanden.')
                    else:
                        st.dataframe(overview_df, use_container_width=True, hide_index=True)

                c_left, c_right = st.columns([1.0, 1.05])

                with c_left:
                    st.markdown('**Bauteil/Bund anklicken**')
                    search_text = st.text_input('Suche', value='', key='manual_zone_search_v84')
                    attr_candidates = [c for c in manual_df.columns if c not in ['X_mm', 'Y_mm', 'Z_mm', 'Manuelle_Reihenfolge', 'Manuelle_Zone']]
                    default_attrs = [c for c in ['Bauteile', 'Länge_mm', 'Breite_mm', 'Höhe_mm', 'Gewicht_kg', 'Ansicht_Attribut'] if c in attr_candidates]
                    selected_attr_cols = st.multiselect(
                        'Attribute in Auswahl anzeigen',
                        attr_candidates,
                        default=default_attrs[:5],
                        key='manual_select_attrs_v84',
                    )
                    p_series = manual_df.get('Pritsche', pd.Series(dtype=str)).astype(str)
                    # Arbeitsliste: unverladen + bereits auf dieser Pritsche.
                    work_mask = p_series.eq('NICHT VERLADEN') | p_series.eq(str(selected_manual_platform))
                    work_df = manual_df.loc[work_mask].copy()
                    if search_text.strip():
                        needle = search_text.strip().lower()
                        work_df = work_df[
                            work_df.get('Bauteile', pd.Series(dtype=str)).astype(str).str.lower().str.contains(needle, na=False)
                            | work_df.get('Einheit_ID', pd.Series(dtype=str)).astype(str).str.lower().str.contains(needle, na=False)
                        ].copy()

                    if work_df.empty:
                        st.warning('Keine Bauteile/Bunde gefunden.')
                    else:
                        # Schnellwahl über Selectbox, damit es auch bei vielen Bauteilen schnell bleibt.
                        def _unit_choice_label(r: pd.Series) -> str:
                            zone_txt = _manual_zone_label(r.get('Manuelle_Zone', ''))
                            p_txt = str(r.get('Pritsche', ''))
                            status = 'frei' if p_txt == 'NICHT VERLADEN' else zone_txt or p_txt
                            pieces = [str(r.get('Einheit_ID',''))]
                            for acol in selected_attr_cols:
                                val = r.get(acol, '')
                                if pd.isna(val):
                                    continue
                                if isinstance(val, float):
                                    pieces.append(f'{acol}: {val:.0f}')
                                else:
                                    sval = str(val)
                                    if len(sval) > 35:
                                        sval = sval[:32] + '...'
                                    pieces.append(f'{acol}: {sval}')
                            pieces.append(status)
                            return ' | '.join([p for p in pieces if p])

                        work_df = work_df.sort_values(['Manuelle_Reihenfolge', 'Einheit_ID'], kind='stable')
                        labels = [_unit_choice_label(r) for _, r in work_df.iterrows()]
                        label_to_id = {label: str(r.get('Einheit_ID')) for label, (_, r) in zip(labels, work_df.iterrows())}
                        selected_label = st.selectbox('Auswahl', labels, key='manual_zone_unit_v84')
                        selected_unit_id = label_to_id.get(selected_label, '')

                        spacer_under = st.number_input(
                            'Einlage unten mm',
                            min_value=0.0,
                            max_value=300.0,
                            value=float(default_spacer),
                            step=5.0,
                            key='manual_zone_spacer_v84',
                        )

                        if st.button('ausgewähltes Element entladen / rückgängig', key='manual_zone_unload_v84', disabled=platform_locked):
                            manual_df = _manual_unload_unit(manual_df, platforms_used_df, selected_unit_id)
                            st.session_state['manual_placements_df'] = clean_placements_dataframe(manual_df)
                            st.session_state['manual_plan_ready_v84'] = False
                            st.rerun()

                        st.markdown('**Zone anklicken**')
                        if platform_locked:
                            st.warning('Diese Pritsche ist abgeschlossen. Zum Ändern zuerst „Pritsche wieder öffnen“.')
                        b1, b2, b3, b4 = st.columns(4)
                        direct_buttons = [
                            (b1, 'VL', 'VL'),
                            (b2, 'VR', 'VR'),
                            (b3, 'HL', 'HL'),
                            (b4, 'HR', 'HR'),
                        ]
                        for col_obj, zone_code, label in direct_buttons:
                            if col_obj.button(label, key=f'manual_zone_direct_{zone_code}_v84', disabled=platform_locked):
                                manual_df = _manual_assign_unit_to_zone(
                                    manual_df,
                                    platforms_used_df,
                                    selected_unit_id,
                                    selected_platform_row,
                                    zone_code,
                                    float(spacer_under),
                                )
                                st.session_state['manual_placements_df'] = clean_placements_dataframe(manual_df)
                                st.session_state['manual_plan_ready_v84'] = False
                                st.rerun()

                    with st.expander('Pritschenwerte kurz ändern', expanded=False):
                        p_mask = platforms_used_df['Pritsche'].astype(str).eq(str(selected_manual_platform))
                        p_cols = [c for c in [
                            'Pritsche', 'Länge_mm', 'Breite_mm', 'Max_Höhe_mm',
                            'Überhang_hinten_mm', 'Überhang_vorne_mm',
                            'Kantholz_erste_Lage_mm', 'Einlage_zwischen_Lagen_mm',
                            'Max_Gewicht_kg', 'Eigengewicht_Pritsche_kg'
                        ] if c in platforms_used_df.columns]
                        original_platform_edit = platforms_used_df.loc[p_mask, p_cols].copy().reset_index(drop=True)
                        edited_platform = st.data_editor(
                            original_platform_edit,
                            use_container_width=True,
                            hide_index=True,
                            num_rows='fixed',
                            key='manual_zone_platform_values_v84',
                        )
                        platform_changed = (
                            not edited_platform.empty
                            and not edited_platform.reset_index(drop=True).equals(original_platform_edit)
                        )
                        if platform_changed:
                            for col in edited_platform.columns:
                                platforms_used_df.loc[p_mask, col] = edited_platform[col].values
                            platforms_used_df = _clean_manual_platforms_dataframe(platforms_used_df)
                            st.session_state['manual_platforms_df'] = platforms_used_df
                            st.session_state['manual_plan_ready_v84'] = False
                            st.rerun()

                with c_right:
                    st.markdown('**Ladeplan BSD / Zonenansicht**')
                    if selected_platform_row is not None:
                        p_mask_info = manual_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(selected_manual_platform))
                        placed_info = manual_df[p_mask_info].copy()
                        used_height = 0.0
                        used_width = 0.0
                        if not placed_info.empty and 'Z_mm' in placed_info.columns:
                            z_vals = pd.to_numeric(placed_info.get('Z_mm'), errors='coerce')
                            h_vals = pd.to_numeric(placed_info.get('Höhe_mm'), errors='coerce')
                            if not (z_vals + h_vals).dropna().empty:
                                used_height = float((z_vals + h_vals).dropna().max())
                            y_vals = pd.to_numeric(placed_info.get('Y_mm'), errors='coerce')
                            b_vals = pd.to_numeric(placed_info.get('Breite_mm'), errors='coerce')
                            if not y_vals.dropna().empty and not (y_vals + b_vals).dropna().empty:
                                used_width = float((y_vals + b_vals).dropna().max() - y_vals.dropna().min())
                        used_length = 0.0
                        x_vals = pd.to_numeric(placed_info.get('X_mm'), errors='coerce') if not placed_info.empty and 'X_mm' in placed_info.columns else pd.Series(dtype=float)
                        l_vals = pd.to_numeric(placed_info.get('Länge_mm'), errors='coerce') if not placed_info.empty and 'Länge_mm' in placed_info.columns else pd.Series(dtype=float)
                        if not x_vals.dropna().empty and not (x_vals + l_vals).dropna().empty:
                            used_length = float((x_vals + l_vals).dropna().max() - x_vals.dropna().min())

                        max_lade_length = _manual_effective_length(selected_platform_row)
                        base_length = safe_number(selected_platform_row.get('Länge_mm'))
                        st.info(
                            f"Lade-Länge max.: {max_lade_length:.0f} mm "
                            f"(Pritsche {base_length:.0f} mm) · "
                            f"aktuelle Länge belegt: {used_length:.0f} mm · "
                            f"max. Breite: {safe_number(selected_platform_row.get('Breite_mm')):.0f} mm · "
                            f"aktuelle Breite: {used_width:.0f} mm · "
                            f"max. Ladehöhe: {safe_number(selected_platform_row.get('Max_Höhe_mm')):.0f} mm · "
                            f"aktuelle Ladehöhe: {used_height:.0f} mm"
                        )
                    zone_grid = _manual_zone_grid(manual_df, selected_manual_platform)
                    if zone_grid.empty:
                        st.info('Noch keine Bauteile auf dieser Pritsche gesetzt.')
                    else:
                        st.dataframe(zone_grid, use_container_width=True, hide_index=True)

                    loaded_on_platform = manual_df[
                        manual_df.get('Pritsche', pd.Series(dtype=str)).astype(str).eq(str(selected_manual_platform))
                    ].copy()
                    if not loaded_on_platform.empty:
                        def _undo_label(r: pd.Series) -> str:
                            zone_txt = _manual_zone_label(r.get('Manuelle_Zone', ''))
                            b = str(r.get('Bauteile') or r.get('Einheit_ID') or '')
                            return f"{r.get('Einheit_ID','')} | {b} | {zone_txt}"
                        undo_labels = [_undo_label(r) for _, r in loaded_on_platform.iterrows()]
                        undo_map = {label: str(r.get('Einheit_ID')) for label, (_, r) in zip(undo_labels, loaded_on_platform.iterrows())}
                        u1, u2 = st.columns([1.4, 0.6])
                        undo_choice = u1.selectbox('verladenes Element rückgängig', undo_labels, key='manual_zone_undo_choice_v84')
                        if u2.button('rückgängig', key='manual_zone_undo_button_v84', disabled=platform_locked):
                            manual_df = _manual_unload_unit(manual_df, platforms_used_df, undo_map.get(undo_choice, ''))
                            st.session_state['manual_placements_df'] = clean_placements_dataframe(manual_df)
                            st.session_state['manual_plan_ready_v84'] = False
                            st.rerun()

                    counts_df = manual_df.copy()
                    loaded_now = int((counts_df.get('Pritsche', pd.Series(dtype=str)).astype(str) != 'NICHT VERLADEN').sum()) if not counts_df.empty else 0
                    free_now = int((counts_df.get('Pritsche', pd.Series(dtype=str)).astype(str) == 'NICHT VERLADEN').sum()) if not counts_df.empty else 0
                    ready_txt = 'berechnet' if bool(st.session_state.get('manual_plan_ready_v84', False)) else 'noch nicht berechnet'
                    st.write(f'Verladen: {loaded_now} · offen: {free_now} · Status: {ready_txt}')

                    if st.button('Ladeplan berechnen / prüfen', key='manual_zone_calculate_plan_v84', type='primary'):
                        validation_df = _manual_validate_zone_plan(st.session_state.get('manual_placements_df', manual_df), platforms_used_df)
                        if validation_df is not None and not validation_df.empty:
                            st.session_state['manual_validation_issues_v84'] = validation_df
                            st.session_state['manual_plan_ready_v84'] = False
                            st.error('Ladeplan wurde nicht berechnet: Grenzen überschritten.')
                            st.dataframe(validation_df, use_container_width=True, hide_index=True)
                        else:
                            calculated_df = _manual_reflow_all_zones(st.session_state.get('manual_placements_df', manual_df), platforms_used_df)
                            st.session_state['manual_placements_df'] = clean_placements_dataframe(calculated_df)
                            platforms_used_df = _manual_set_platform_status(platforms_used_df, selected_manual_platform, 'Berechnet / geprüft')
                            st.session_state['manual_platforms_df'] = platforms_used_df
                            st.session_state['manual_validation_issues_v84'] = pd.DataFrame()
                            st.session_state['manual_plan_ready_v84'] = True
                            st.rerun()

                    validation_show = st.session_state.get('manual_validation_issues_v84', pd.DataFrame())
                    if validation_show is not None and not validation_show.empty:
                        st.warning('Letzte Kontrolle hat Fehler gefunden:')
                        st.dataframe(validation_show, use_container_width=True, hide_index=True)

                    with st.expander('Ansicht prüfen', expanded=False):
                        st.caption('Die Ansicht wird bewusst erst nach Klick erstellt. Dadurch reagiert die manuelle Verladung schneller.')
                        view_choice = st.radio(
                            'Ansicht',
                            ['Draufsicht', 'Seitenansicht', 'Vorderansicht', 'Rückansicht'],
                            horizontal=True,
                            key='manual_zone_view_v84',
                        )
                        create_view = st.button('Ansicht erstellen / aktualisieren', key='manual_zone_create_view_v84')
                        if create_view:
                            if not bool(st.session_state.get('manual_plan_ready_v84', False)):
                                st.warning('Bitte zuerst „Ladeplan berechnen / prüfen“ klicken.')
                                st.stop()
                            manual_view_df = clean_placements_dataframe(st.session_state.get('manual_placements_df', manual_df))
                            display_tmp, _ = add_underbau_rows_to_placements(
                                manual_view_df,
                                platforms_used_df,
                                min_support_ratio=float(min_support_ratio),
                                min_underbau_height=float(min_underbau_height),
                                enabled=False,
                            )
                            view_map = {
                                'Draufsicht': 'top',
                                'Seitenansicht': 'side',
                                'Vorderansicht': 'front',
                                'Rückansicht': 'back',
                            }
                            st.plotly_chart(
                                draw_loading_view(display_tmp, platforms_used_df, selected_manual_platform, view_map[view_choice]),
                                use_container_width=True,
                                key=f'manual_zone_plot_v84_{selected_manual_platform}_{view_map[view_choice]}',
                            )
                        else:
                            st.caption('Noch keine Ansicht erstellt.')

                # Turbo-Manuell:
                # Beim Anklicken nur Zonen speichern. Fachliche Berechnung erst über Button.
                edited_placements_df = clean_placements_dataframe(st.session_state.get('manual_placements_df', manual_df))
                if bool(st.session_state.get('manual_plan_ready_v84', False)):
                    edited_summary_df = recompute_summary_from_placements(edited_placements_df, platforms_used_df) if not platforms_used_df.empty else summary_df
                    warnings_plan_df = compute_loading_warnings(edited_placements_df, platforms_used_df)
                    display_placements_df = edited_placements_df.copy()
                    if bool(underbau_enabled):
                        display_placements_df, underbau_warnings_df = add_underbau_rows_to_placements(
                            edited_placements_df,
                            platforms_used_df,
                            min_support_ratio=float(min_support_ratio),
                            min_underbau_height=float(min_underbau_height),
                            enabled=True,
                            draw_underbau_rows=bool(draw_underbau_rows),
                        )
                        if underbau_warnings_df is not None and not underbau_warnings_df.empty:
                            warnings_plan_df = pd.concat([warnings_plan_df, underbau_warnings_df], ignore_index=True, sort=False) if not warnings_plan_df.empty else underbau_warnings_df
                else:
                    edited_summary_df = recompute_summary_from_placements(edited_placements_df, platforms_used_df) if not platforms_used_df.empty else summary_df
                    warnings_plan_df = pd.DataFrame()
                    display_placements_df = edited_placements_df.copy()

    with tab4:
        bsd_header_df, bsd_matrix_df = create_all_bsd_matrices(
            display_placements_df,
            platforms_used_df,
            edited_summary_df,
            warnings_plan_df,
            project_meta=project_meta,
        )
        st.markdown('**Ladeplan BSD je Pritsche**')
        st.caption('Echte 6-Spalten-BSD-Matrix: Bundteile bleiben zusammen; Einlage trennt keinen Bundblock.')

        if bsd_header_df.empty or bsd_matrix_df.empty:
            st.warning('Für die aktuelle Verladung wurde kein Ladeplan BSD erzeugt.')
        else:
            selected_bsd_platform = st.selectbox('Pritsche für Ladeplan BSD', bsd_header_df['Pritsche'].astype(str).tolist(), key='bsd_platform_select')
            bsd_info = bsd_header_df[bsd_header_df['Pritsche'].astype(str) == selected_bsd_platform]
            if not bsd_info.empty:
                hrow = bsd_info.iloc[0]
                c1, c2, c3, c4, c5 = st.columns(5)
                c1.metric('Gesamtgewicht', f"{safe_number(hrow.get('Gesamtgewicht_kg')):.0f} kg")
                c2.metric('Frachthöhe', f"{safe_number(hrow.get('Frachthöhe_mm')):.0f} mm")
                c3.metric('Länge gesamt', f"{safe_number(hrow.get('Länge_gesamt_mm')):.0f} mm")
                c4.metric('Breite gesamt', f"{safe_number(hrow.get('Breite_gesamt_mm')):.0f} mm")
                c5.metric('Warnungen', int(safe_number(hrow.get('Warnungen'))))

            selected_matrix = bsd_matrix_df[bsd_matrix_df['Pritsche'].astype(str) == selected_bsd_platform].copy()
            st.caption('Hinweis: ↔ = mittiges / breites Element, nur einmal dargestellt.')
            st.code(format_bsd_simple_text_matrix(selected_matrix), language='text')
            display_cols = ['Lage'] + [col for col in _bsd_position_cols() if col in selected_matrix.columns]
            with st.expander('Technische BSD-Matrix anzeigen', expanded=False):
                st.dataframe(selected_matrix[display_cols], use_container_width=True, hide_index=True)

            with st.expander('Alle Ladeplan-BSD-Kopfdaten und Matrizen anzeigen', expanded=False):
                st.markdown('**Kopfdaten**')
                st.dataframe(bsd_header_df, use_container_width=True, hide_index=True)
                st.markdown('**Matrix alle Pritschen**')
                st.dataframe(bsd_matrix_df, use_container_width=True, hide_index=True)

    with tab5:
        if warnings_plan_df.empty:
            st.success('Keine Warnungen gefunden.')
        else:
            severe_count = len(warnings_plan_df)
            st.warning(f'{severe_count} Warnung(en) gefunden.')
            st.dataframe(warnings_plan_df, use_container_width=True, hide_index=True)

    with tab6:
        if platforms_used_df.empty:
            st.warning('Keine Pritsche für die Ansicht vorhanden.')
        else:
            selected_platform = st.selectbox('Fuhre / Pritsche für Ansicht', platforms_used_df['Pritsche'].tolist())
            info_row = edited_summary_df[edited_summary_df['Pritsche'] == selected_platform]
            if not info_row.empty:
                row = info_row.iloc[0]
                c1, c2, c3, c4 = st.columns(4)
                c1.metric('Länge genutzt', f"{row['Länge genutzt_mm']:.0f} mm")
                c2.metric('Breite genutzt', f"{row['Breite genutzt_mm']:.0f} mm")
                c3.metric('Höhe genutzt', f"{row['Höhe genutzt_mm']:.0f} mm")
                c4.metric('Gesamtgewicht', f"{safe_number(row.get('Gesamtgewicht inkl. Pritsche_kg')):.0f} kg")

            col1, col2 = st.columns(2)
            with col1:
                st.plotly_chart(draw_loading_view(display_placements_df, platforms_used_df, selected_platform, 'side'), use_container_width=True, key=f'ansicht_side_{selected_platform}')
            with col2:
                st.plotly_chart(draw_loading_view(display_placements_df, platforms_used_df, selected_platform, 'back'), use_container_width=True, key=f'ansicht_back_{selected_platform}')
            col3, col4 = st.columns(2)
            with col3:
                st.plotly_chart(draw_loading_view(display_placements_df, platforms_used_df, selected_platform, 'top'), use_container_width=True, key=f'ansicht_top_{selected_platform}')
            with col4:
                st.plotly_chart(draw_loading_view(display_placements_df, platforms_used_df, selected_platform, 'front'), use_container_width=True, key=f'ansicht_front_{selected_platform}')

            # Eigene drehbare 3D-Verladung direkt aus denselben realen
            # Positionen wie PDF und Diagnose, nicht aus einer Attrappe.
            with st.expander(
                '3D-Verladung – X/Y/Z, vorne/hinten und Überhang',
                expanded=False,
            ):
                from loading_3d_viewer import (
                    make_loading_3d_figure, overhang_dimensions,
                )
                selected_row = platforms_used_df.loc[
                    platforms_used_df['Pritsche'].astype(str).eq(str(selected_platform))
                ].iloc[0]
                actual_rows = display_placements_df.loc[
                    display_placements_df['Pritsche'].astype(str).eq(str(selected_platform))
                ].copy()
                dimensions = overhang_dimensions(actual_rows, selected_row)
                st.caption(
                    'Nullpunkt X=0 am hinteren Pritschenende, '
                    'X positiv nach vorne. Hinten liegt Überhang bei X<0; '
                    'vorne bei X über der Pritschenlänge. '
                    'Bunde werden mit ihren einzeln beschrifteten Elementen dargestellt. '
                    'Bei kürzerem oder schmalerem unterstem Element wird der gesamte Bund in X und Y mittig gebildet. '
                    'Mit der Maus drehen/zoomen; beim Überfahren erscheinen '
                    'Bauteilnummer, Bundnummer und Masse. In der Legende können '
                    'ganze Bunde ein- und ausgeblendet werden.'
                )
                cm1, cm2, cm3 = st.columns(3)
                cm1.metric('Pritschenlänge', f"{dimensions['deck_length_mm']:.0f} mm")
                cm2.metric(
                    'Tatsächlicher Überhang hinten',
                    f"{dimensions['rear_overhang_mm']:.0f} mm",
                )
                cm3.metric(
                    'Tatsächlicher Überhang vorne',
                    f"{dimensions['front_overhang_mm']:.0f} mm",
                )
                viewer = make_loading_3d_figure(actual_rows, selected_row)
                st.plotly_chart(
                    viewer, use_container_width=True,
                    key=f'ansicht_3d_{selected_platform}',
                )
                st.download_button(
                    '3D-Verladung als interaktive HTML-Datei speichern',
                    data=viewer.to_html(
                        full_html=True, include_plotlyjs=True
                    ).encode('utf-8'),
                    file_name='Verladung_3D_Koordinaten.html',
                    mime='text/html',
                    key=f'ansicht_3d_download_{selected_platform}',
                )

    with tab7:
        if 'bsd_header_df' not in locals() or 'bsd_matrix_df' not in locals():
            bsd_header_df, bsd_matrix_df = create_all_bsd_matrices(
                display_placements_df, platforms_used_df, edited_summary_df,
                warnings_plan_df, project_meta=project_meta)
        diagnostic_plan = (
            st.session_state.get('automatic_loading_plan_v84', {})
            if verladeart == 'Automatisch' else {}
        )
        render_diagnostic_download(
            st, snapshot=diagnostic_plan.get('diagnostic_snapshot'),
            current_settings=diagnostic_current_settings,
            tables={
                'positionen_aktuell': edited_placements_df,
                'positionen_pdf_bsd': display_placements_df,
                'positionen_automatik': diagnostic_plan.get('placements'),
                'verladeeinheiten': units_df,
                'pritschen_verwendet': platforms_used_df,
                'zusammenfassung': edited_summary_df,
                'fuhren': fuhren_log_df,
                'warnungen': warnings_plan_df,
                'variantenentscheidungen': diagnostic_plan.get('longitudinal_diagnostic_report'),
                'bsd_matrix': bsd_matrix_df,
                'aktuelle_eingabeteile': sorted_parts_for_loading,
                'aktuelle_pritschenkonfiguration': pritschen_edit,
                'aktuelle_fuhrenoptionen': options_edit,
            },
            checks={
                'geometriekonflikte': lambda: find_geometry_conflicts(
                    edited_placements_df, platforms_used_df),
                'auflagekette': lambda: _pinned_manual_support_chain_issues(
                    edited_placements_df, platforms_used_df),
                'physische_kollisionen': lambda: _pinned_manual_physical_conflicts(
                    edited_placements_df),
                'ladeplanwarnungen': lambda: compute_loading_warnings(
                    edited_placements_df, platforms_used_df),
                'auflage_je_einheit': lambda: support_diagnostic_table(
                    edited_placements_df, platforms_used_df,
                    init_platform_state, _support_metrics_for_candidate),
            },
            metadata={
                'settings_changed_since_calculation': bool(plan_is_stale),
                'calculation_seconds_total': diagnostic_plan.get('diagnostic_elapsed_seconds'),
                'search_runs': diagnostic_plan.get('diagnostic_runs', {}),
                'variant_decision': diagnostic_plan.get('comparison_text', ''),
                'input_signature_calculation': diagnostic_plan.get('signature'),
                'input_signature_current': automatic_input_signature,
                'plan_mode': verladeart,
            },
        )
        st.divider()
        # Falls der Ladeplan-BSD-Tab nicht angezeigt wurde, trotzdem für den Export erstellen.
        if 'bsd_header_df' not in locals() or 'bsd_matrix_df' not in locals():
            bsd_header_df, bsd_matrix_df = create_all_bsd_matrices(display_placements_df, platforms_used_df, edited_summary_df, warnings_plan_df, project_meta=project_meta)

        st.subheader('A3-Pritschenplan PDF')
        st.info(
            'Hauptausgabe ist wieder der A3-Pritschenplan als PDF. Die PDF enthält die grosse grafische Darstellung '
            'mit Seitenansicht, Rückansicht, Vorderansicht, Draufsicht und den kleinen Ladeplan-BSD-Seiten je Pritsche. '
            'Excel bleibt als Begleitdatei mit den kleinen BSD-Zetteln erhalten.'
        )

        try:
            pdf_data = create_loading_pdf(
                display_placements_df,
                platforms_used_df,
                edited_summary_df,
                warnings_plan_df,
                project_name=source_name,
                project_meta=project_meta,
                logo_bytes=logo_bytes,
            )
            st.download_button(
                label='A3-Pritschenplan als PDF herunterladen',
                data=pdf_data,
                file_name=f"{source_name.replace('.bvx', '').replace('.BVX', '').replace('.xlsx', '')}_pritschenplan_a3.pdf",
                mime='application/pdf',
                type='primary',
            )
        except RuntimeError as exc:
            st.warning(str(exc))

        st.divider()
        st.subheader('Excel-Daten / kleine BSD-Zettel')
        st.caption('Die Excel-Datei enthält die kleinen BSD-/Pritschenzettel und bei aktivierter Option zusätzliche Bund-Begleitzettel A:K.')

        excel_data = create_loading_excel(
            sorted_parts,
            units_df,
            display_placements_df,
            platforms_used_df,
            edited_summary_df,
            options_df=options_edit,
            fuhren_log_df=fuhren_log_df,
            warnings_df=warnings_plan_df,
            bsd_header_df=bsd_header_df,
            bsd_matrix_df=bsd_matrix_df,
            project_meta=project_meta,
            logo_bytes=logo_bytes,
            bundle_overview_only=bool(bundle_overview_only),
        )
        st.download_button(
            label='Excel-Begleitdatei herunterladen',
            data=excel_data,
            file_name=f"{source_name.replace('.bvx', '').replace('.BVX', '').replace('.xlsx', '')}_verladeplan_bsd.xlsx",
            mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )

        st.markdown('''
        **Hinweis:** Diese Version erstellt den A3-Pritschenplan als Hauptausgabe im PDF.
        Die Excel-Datei enthält kleine BSD-Zettel. Manuelles Umplatzieren erfolgt über Excel-artige Tabelle, fachliche Vergabe und Live-Skizze.
        Drag-and-drop ist nicht enthalten.
        ''')


def main():
    st.set_page_config(
        page_title='BVX Auswertung / Verladeplanung',
        page_icon='🔧',
        layout='wide',
        initial_sidebar_state='expanded'
    )

    st.markdown('''
        <style>
        .main-header {
            font-size: 2.2rem;
            font-weight: bold;
            color: #1a1a2e;
            margin-bottom: 0.4rem;
        }
        .app-logo-wrap {
            margin-top: -0.4rem;
            margin-bottom: 0.55rem;
            min-height: 80px;
        }
        </style>
    ''', unsafe_allow_html=True)

    # V84:
    # App-Logo fix sichtbar oben in der Hauptseite.
    # Das ist NICHT das optionale Dokument-Logo für PDF/Excel.
    # Anzeige über HTML-data-uri, damit Streamlit das Bild nicht still verschluckt.
    app_logo_b64 = str(DEFAULT_LOGO_B64 or '').strip()
    if app_logo_b64:
        st.markdown(
            f'''
            <div class="app-logo-wrap">
                <img src="data:image/jpeg;base64,{app_logo_b64}"
                     style="width:180px; max-width:35vw; height:auto; object-fit:contain; display:block;">
            </div>
            ''',
            unsafe_allow_html=True
        )
    st.markdown('<p class="main-header">BVX Auswertung / Verladeplanung</p>', unsafe_allow_html=True)

    with st.sidebar:
        st.header('Modul')
        module = st.radio('Bereich wählen', ['BVX Auswertung', 'Verladeplanung'], index=0)

        st.divider()
        if module == 'BVX Auswertung':
            st.subheader('BVX Analyse Import')
            analysis_file = st.file_uploader(
                'BVX-Datei für Analyse hochladen',
                type=['bvx', 'BVX'],
                key='analysis_upload',
                help='Normale BVX-Auswertung mit Operationen und Export.'
            )
            loading_file = None
            parts_excel_file = None
            logo_file = None
            if analysis_file:
                st.success(f'{analysis_file.name}')
        else:
            st.subheader('Verlade Import')
            loading_file = st.file_uploader(
                'BVX-Datei für Verladung hochladen',
                type=['bvx', 'BVX'],
                key='loading_upload',
                help='Eigenständiger Import für Verladeplanung.'
            )
            parts_excel_file = st.file_uploader(
                'Bauteile-Excel laden, falls keine BVX vorhanden ist',
                type=['xlsx'],
                key='parts_excel_upload',
                help='Excel mit Blatt Bauteile oder Produktionsliste: Länge/Breite in m oder mm, Höhe in mm, STK, Bezeichnung, Pak usw.'
            )
            transport_excel_file = st.file_uploader(
                'Excel Pritschen/Fuhren laden',
                type=['xlsx'],
                key='transport_excel_upload',
                help='Stammdaten mit Fuhrenoptionen, Pritschen und Standards.'
            )
            logo_file = st.file_uploader(
                'Logo für Dokumente hochladen (optional)',
                type=['png', 'jpg', 'jpeg'],
                key='logo_upload',
                help='Optionales Dokument-Logo für PDF/Excel. Das eingebaute App-Logo steht nur oben in der App.'
            )
            analysis_file = None
            if loading_file:
                st.success(f'BVX: {loading_file.name}')
            if parts_excel_file and not loading_file:
                st.success(f'Bauteile-Excel: {parts_excel_file.name}')
            if transport_excel_file:
                st.success(f'Excel: {transport_excel_file.name}')
            if logo_file:
                st.success(f'Logo: {logo_file.name}')

    if module == 'BVX Auswertung':
        render_analysis_module(analysis_file)
    else:
        render_loading_module(loading_file, transport_excel_file, logo_file, parts_excel_file)


if __name__ == '__main__':
    main()
