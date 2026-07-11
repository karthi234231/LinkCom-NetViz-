from __future__ import annotations

###############################################################################
# Imports
###############################################################################

import re
import math
import logging
from pathlib import Path
from datetime import datetime
from collections import defaultdict, Counter
from dataclasses import dataclass, field
from typing import (
    Dict,
    List,
    Optional,
    Set,
    Iterable,
    Any,
)

import pandas as pd

###############################################################################
# Logging
###############################################################################

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("linkedin_categorizer")

###############################################################################
# CSV Columns
###############################################################################

CSV_COLUMNS = [
    "First Name",
    "Last Name",
    "URL",
    "Email Address",
    "Company",
    "Position",
    "Connected On"
]

###############################################################################
# Constants
###############################################################################

UNKNOWN = "Unknown"
DEFAULT_PAGE_SIZE = 40

###############################################################################
# Company Cleanup
###############################################################################

COMPANY_SUFFIXES = {
    "private", "limited", "private limited", "pvt", "pvt.",
    "ltd", "ltd.", "inc", "inc.", "llc", "corp", "corporation",
    "co", "co.", "company", "technologies", "technology",
    "tech", "solutions", "solution", "consulting",
    "services", "service", "india", "global"
}

UNKNOWN_COMPANIES = {
    "", "-", "na", "n a", "none", "null", "nan"
}

###############################################################################
# Role Aliases
###############################################################################

ROLE_ALIASES = {
    "sde": "software engineer",
    "sde1": "software engineer i",
    "sde2": "software engineer ii",
    "sde3": "software engineer iii",
    "software developer": "software engineer",
    "backend developer": "backend engineer",
    "frontend developer": "frontend engineer",
    "full stack developer": "full stack engineer",
    "fullstack developer": "full stack engineer",
    "associate software engineer": "software engineer",
    "associate software engineer ii": "software engineer ii",
    "sr software engineer": "senior software engineer",
    "sr engineer": "senior engineer",
    "qa": "qa engineer",
    "quality analyst": "qa engineer",
    "quality assurance": "qa engineer",
    "google student ambassador": "student ambassador"
}

###############################################################################
# Seniority
###############################################################################

ROLE_PRIORITY = {
    "founder": 1000,
    "co-founder": 995,
    "owner": 990,
    "chairman": 980,
    "chief executive officer": 970,
    "ceo": 970,
    "chief technology officer": 960,
    "cto": 960,
    "chief operating officer": 955,
    "coo": 955,
    "chief financial officer": 950,
    "cfo": 950,
    "president": 940,
    "vice president": 930,
    "vp": 930,
    "avp": 925,
    "general manager": 915,
    "director": 900,
    "head": 890,
    "principal": 885,
    "distinguished engineer": 880,
    "architect": 875,
    "staff engineer": 870,
    "lead": 860,
    "engineering manager": 850,
    "manager": 840,
    "technical program manager": 835,
    "product manager": 830,
    "project manager": 825,
    "consultant": 810,
    "senior software engineer": 800,
    "senior engineer": 795,
    "software engineer iii": 790,
    "software engineer ii": 785,
    "software engineer": 780,
    "developer": 770,
    "machine learning engineer": 760,
    "ai engineer": 755,
    "data scientist": 750,
    "backend engineer": 745,
    "frontend engineer": 740,
    "full stack engineer": 735,
    "qa engineer": 720,
    "test engineer": 715,
    "analyst": 700,
    "associate": 680,
    "specialist": 670,
    "executive": 660,
    "trainee": 650,
    "intern": 500,
    "student": 400
}

###############################################################################
# Dataclasses
###############################################################################

@dataclass(slots=True)
class Person:
    first_name: str
    last_name: str
    full_name: str
    profile_url: str
    email: str
    company: str
    role: str
    connected_on: Optional[datetime]
    normalized_company: str = UNKNOWN
    normalized_role: str = UNKNOWN
    seniority_score: int = 0
    tags: Set[str] = field(default_factory=set)

    def to_dict(self):
        return {
            "name": self.full_name,
            "company": self.company,
            "role": self.role,
            "email": self.email,
            "profile": self.profile_url,
            "score": self.seniority_score,
            "connected_on": self.connected_on
        }

###############################################################################
# Engine
###############################################################################

class LinkedInCategorizer:
    
    def __init__(self):
        # Main Data
        self.people: List[Person] = []
        
        # Indexes
        self.company_map = defaultdict(list)
        self.role_map = defaultdict(list)
        self.name_map = {}
        self.email_map = {}
        self.profile_map = {}
        
        # Cached Lists
        self.company_cards = []
        self.role_cards = []
        
        # Dashboard
        self.stats = {}
        
        # Search Cache with limit
        self.search_cache = {}
        self._max_cache_size = 100
        
        # Initialization Flag
        self.initialized = False

    ###########################################################################
    # Utility Functions
    ###########################################################################

    @staticmethod
    def safe(value):
        if pd.isna(value):
            return ""
        return str(value).strip()

    @staticmethod
    def parse_date(value):
        if not value:
            return None
        try:
            return datetime.strptime(value, "%d %b %Y")
        except Exception:
            return None

    ###########################################################################
    # Company Cleaning
    ###########################################################################

    @staticmethod
    def clean_company(company: str) -> str:
        company = LinkedInCategorizer.safe(company)
        if not company:
            return UNKNOWN
        
        company = company.lower()
        company = company.replace("&", " and ")
        company = re.sub(r"[.,()/\-]", " ", company)
        company = re.sub(r"\s+", " ", company).strip()
        
        if company in UNKNOWN_COMPANIES:
            return UNKNOWN
        
        words = []
        for word in company.split():
            if word not in COMPANY_SUFFIXES:
                words.append(word)
        
        company = " ".join(words).strip()
        if not company:
            return UNKNOWN
        
        return company.title()

    ###########################################################################
    # Role Cleaning
    ###########################################################################

    @staticmethod
    def normalize_role(role: str) -> str:
        role = LinkedInCategorizer.safe(role)
        if not role:
            return UNKNOWN
        
        role = role.lower()
        role = re.sub(r"\s+", " ", role).strip()
        role = ROLE_ALIASES.get(role, role)
        return role.title()

    ###########################################################################
    # Seniority Score
    ###########################################################################

    @staticmethod
    def role_score(role: str) -> int:
        if not role:
            return 0
        
        role = role.lower()
        score = 0
        for keyword, value in ROLE_PRIORITY.items():
            if keyword in role:
                score = max(score, value)
        return score

    ###########################################################################
    # Reset
    ###########################################################################

    def reset(self):
        logger.info("Resetting Engine")
        self.people.clear()
        self.company_map.clear()
        self.role_map.clear()
        self.name_map.clear()
        self.email_map.clear()
        self.profile_map.clear()
        self.company_cards.clear()
        self.role_cards.clear()
        self.search_cache.clear()
        self.stats.clear()
        self.initialized = False

    ###########################################################################
    # CSV Loader
    ###########################################################################

    def load_csv(self, csv_path: str):
        self.reset()
        csv_path = Path(csv_path)
        
        if not csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {csv_path}")
        
        logger.info("Loading CSV")
        
        # Auto-detect header
        header_line = None
        with open(csv_path, encoding="utf-8") as f:
            for index, line in enumerate(f):
                if "First Name" in line and "Last Name" in line:
                    header_line = index
                    break
        
        if header_line is None:
            raise ValueError("LinkedIn CSV Header not found.")
        
        try:
            df = pd.read_csv(csv_path, skiprows=header_line, encoding="utf-8")
        except Exception as e:
            raise ValueError(f"Error reading CSV: {e}")
        
        # Validate columns
        missing = [col for col in CSV_COLUMNS if col not in df.columns]
        if missing:
            raise ValueError(f"Missing Columns: {missing}")
        
        logger.info(f"Connections Loaded: {len(df)}")
        
        for _, row in df.iterrows():
            first = self.safe(row["First Name"])
            last = self.safe(row["Last Name"])
            full_name = f"{first} {last}".strip()
            company = self.safe(row["Company"])
            role = self.safe(row["Position"])
            
            person = Person(
                first_name=first,
                last_name=last,
                full_name=full_name if full_name else "Unknown",
                profile_url=self.safe(row["URL"]),
                email=self.safe(row["Email Address"]),
                company=company if company else UNKNOWN,
                role=role if role else UNKNOWN,
                connected_on=self.parse_date(self.safe(row["Connected On"]))
            )
            
            person.normalized_company = self.clean_company(person.company)
            person.normalized_role = self.normalize_role(person.role)
            person.seniority_score = self.role_score(person.normalized_role)
            
            self.people.append(person)
        
        logger.info(f"People Objects Created: {len(self.people)}")

    ###########################################################################
    # Build Indexes
    ###########################################################################

    def build_indexes(self):
        logger.info("Building indexes...")
        
        self.company_map.clear()
        self.role_map.clear()
        self.name_map.clear()
        self.email_map.clear()
        self.profile_map.clear()
        
        # Build Fast Lookup Maps
        for person in self.people:
            self.company_map[person.normalized_company].append(person)
            self.role_map[person.normalized_role].append(person)
            self.name_map[person.full_name.lower()] = person
            
            if person.email:
                self.email_map[person.email.lower()] = person
            if person.profile_url:
                self.profile_map[person.profile_url.lower()] = person
        
        # Sort Company Members
        for company in self.company_map:
            self.company_map[company].sort(
                key=lambda p: (-p.seniority_score, p.full_name.lower())
            )
        
        # Sort Role Members
        for role in self.role_map:
            self.role_map[role].sort(
                key=lambda p: (-p.seniority_score, p.full_name.lower())
            )
        
        # Build Company Cards
        self.company_cards.clear()
        for company, people in self.company_map.items():
            top_person = people[0]
            self.company_cards.append({
                "company": company,
                "count": len(people),
                "top_role": top_person.normalized_role,
                "top_score": top_person.seniority_score,
                "latest_connection": max(
                    (p.connected_on for p in people if p.connected_on),
                    default=None
                )
            })
        
        self.company_cards.sort(
            key=lambda x: (-x["count"], -x["top_score"], x["company"])
        )
        
        # Build Role Cards
        self.role_cards.clear()
        for role, people in self.role_map.items():
            self.role_cards.append({
                "role": role,
                "count": len(people)
            })
        
        self.role_cards.sort(key=lambda x: (-x["count"], x["role"]))
        
        logger.info(f"Companies Indexed: {len(self.company_cards)}")
        logger.info(f"Roles Indexed: {len(self.role_cards)}")

    ###########################################################################
    # Statistics
    ###########################################################################

    def generate_statistics(self):
        logger.info("Generating statistics...")
        
        company_counter = Counter()
        role_counter = Counter()
        score_counter = Counter()
        monthly_counter = Counter()
        
        for person in self.people:
            company_counter[person.normalized_company] += 1
            role_counter[person.normalized_role] += 1
            score_counter[person.seniority_score] += 1
            
            if person.connected_on:
                month = person.connected_on.strftime("%Y-%m")
                monthly_counter[month] += 1
        
        self.stats = {
            "total_connections": len(self.people),
            "companies": len(company_counter),
            "roles": len(role_counter),
            "top_companies": company_counter.most_common(50),
            "top_roles": role_counter.most_common(50),
            "score_distribution": dict(score_counter),
            "monthly_connections": dict(sorted(monthly_counter.items()))
        }
        
        logger.info("Statistics Ready")
        return self.stats

    ###########################################################################
    # Company APIs
    ###########################################################################

    def get_companies(self):
        return self.company_cards

    def get_company(self, company_name: str):
        if not company_name:
            return None
        company_name = self.clean_company(company_name)
        for company in self.company_cards:
            if company["company"] == company_name:
                return company
        return None

    def company_exists(self, company_name: str):
        company_name = self.clean_company(company_name)
        return company_name in self.company_map

    def company_count(self):
        return len(self.company_cards)

    def get_company_people(self, company_name: str) -> List[Person]:
        company_name = self.clean_company(company_name)
        return self.company_map.get(company_name, [])

    def company_people_count(self, company: str) -> int:
        company = self.clean_company(company)
        return len(self.company_map.get(company, []))

    def get_company_people_paginated(self, company_name: str, page: int = 1, page_size: int = DEFAULT_PAGE_SIZE):
        people = self.get_company_people(company_name)
        total = len(people)
        start = (page - 1) * page_size
        end = start + page_size
        
        return {
            "items": people[start:end],
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": math.ceil(total / page_size) if total > 0 else 1
        }

    def search_companies(self, text: str):
        text = self.safe(text).lower()
        if not text:
            return self.company_cards
        
        result = []
        for company in self.company_cards:
            if text in company["company"].lower() or text in company["top_role"].lower():
                result.append(company)
        return result

    def top_companies(self, limit: int = 20):
        return self.company_cards[:limit]

    def has_company(self, company: str) -> bool:
        company = self.clean_company(company)
        return company in self.company_map

    def top_people(self, company: str, limit: int = 10):
        company = self.clean_company(company)
        people = self.company_map.get(company, [])
        return people[:limit]

    def company_statistics(self, company: str):
        company = self.clean_company(company)
        people = self.company_map.get(company, [])
        
        if not people:
            return None
        
        role_counter = Counter(p.normalized_role for p in people)
        highest = max(people, key=lambda x: x.seniority_score)
        
        return {
            "connections": len(people),
            "roles": len(role_counter),
            "highest_role": highest.role,
            "highest_score": highest.seniority_score,
            "top_roles": role_counter.most_common(8)
        }

    def company_head(self, company: str):
        company = self.clean_company(company)
        people = self.company_map.get(company, [])
        return people[0] if people else None

    ###########################################################################
    # Role APIs
    ###########################################################################

    def get_roles(self):
        return self.role_cards

    def get_role_people(self, role: str):
        role = self.normalize_role(role)
        return self.role_map.get(role, [])

    def get_role_people_paginated(self, role: str, page: int = 1, page_size: int = DEFAULT_PAGE_SIZE):
        people = self.get_role_people(role)
        total = len(people)
        start = (page - 1) * page_size
        end = start + page_size
        
        return {
            "items": people[start:end],
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": math.ceil(total / page_size) if total > 0 else 1
        }

    def top_roles(self, limit: int = 20):
        return self.role_cards[:limit]

    ###########################################################################
    # Global Search
    ###########################################################################

    def search(self, text: str) -> List[Person]:
        text = self.safe(text).lower()
        
        if not text:
            return sorted(self.people, key=lambda p: (-p.seniority_score, p.full_name.lower()))
        
        # Check cache
        if text in self.search_cache:
            return self.search_cache[text]
        
        results = []
        for person in self.people:
            if (text in person.full_name.lower() or
                text in person.company.lower() or
                text in person.normalized_company.lower() or
                text in person.role.lower() or
                text in person.normalized_role.lower() or
                text in person.email.lower() or
                text in person.profile_url.lower()):
                results.append(person)
        
        results.sort(key=lambda p: (-p.seniority_score, p.full_name.lower()))
        
        # Cache with limit
        if len(self.search_cache) >= self._max_cache_size:
            # Remove oldest entry
            self.search_cache.pop(next(iter(self.search_cache)))
        self.search_cache[text] = results
        
        return results

    def search_paginated(self, text: str, page: int = 1, page_size: int = DEFAULT_PAGE_SIZE):
        results = self.search(text)
        total = len(results)
        start = (page - 1) * page_size
        end = start + page_size
        
        return {
            "items": results[start:end],
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": math.ceil(total / page_size) if total > 0 else 1
        }

    ###########################################################################
    # Advanced Search
    ###########################################################################

    def advanced_search(self, name=None, company=None, role=None, min_score=None, max_score=None):
        people = self.people
        
        if name:
            name = name.lower()
            people = [p for p in people if name in p.full_name.lower()]
        
        if company:
            company = self.clean_company(company)
            people = [p for p in people if p.normalized_company == company]
        
        if role:
            role = self.normalize_role(role)
            people = [p for p in people if p.normalized_role == role]
        
        if min_score is not None:
            people = [p for p in people if p.seniority_score >= min_score]
        
        if max_score is not None:
            people = [p for p in people if p.seniority_score <= max_score]
        
        people.sort(key=lambda p: (-p.seniority_score, p.full_name.lower()))
        return people

    ###########################################################################
    # Duplicate Detection
    ###########################################################################

    def find_duplicates(self):
        duplicates = []
        seen = {}
        
        for person in self.people:
            key = (person.full_name.lower(), person.profile_url.lower())
            if key in seen:
                duplicates.append(person)
            else:
                seen[key] = person
        
        return duplicates

    ###########################################################################
    # Recent Connections
    ###########################################################################

    def recent_connections(self, limit: int = 30):
        people = [p for p in self.people if p.connected_on]
        people.sort(key=lambda p: p.connected_on, reverse=True)
        return people[:limit]

    ###########################################################################
    # Helpers
    ###########################################################################

    def total_people(self):
        return len(self.people)

    def total_companies(self):
        return len(self.company_map)

    def total_roles(self):
        return len(self.role_map)

    def has_data(self):
        return len(self.people) > 0

    def unique_companies(self):
        return sorted(self.company_map.keys())

    def unique_roles(self):
        return sorted(self.role_map.keys())

    def get_person(self, profile_url: str):
        for person in self.people:
            if person.profile_url == profile_url:
                return person
        return None

    ###########################################################################
    # Built-in Filters
    ###########################################################################

    def recruiters(self):
        keywords = ["recruit", "recruiter", "talent", "talent acquisition", "human resource", "hr", "hiring"]
        people = [p for p in self.people if any(word in p.role.lower() for word in keywords)]
        return sorted(people, key=lambda p: (-p.seniority_score, p.full_name.lower()))

    def founders(self):
        keywords = ["founder", "co-founder", "owner"]
        people = [p for p in self.people if any(word in p.role.lower() for word in keywords)]
        return sorted(people, key=lambda p: (-p.seniority_score, p.full_name.lower()))

    def executives(self):
        keywords = ["chief", "ceo", "cto", "cfo", "coo", "president", "vice president", "vp", "director"]
        people = [p for p in self.people if any(word in p.role.lower() for word in keywords)]
        return sorted(people, key=lambda p: (-p.seniority_score, p.full_name.lower()))

    def managers(self):
        keywords = ["manager", "lead", "head", "director", "vp", "vice president"]
        people = [p for p in self.people if any(word in p.role.lower() for word in keywords)]
        return sorted(people, key=lambda p: (-p.seniority_score, p.full_name.lower()))

    def engineers(self):
        keywords = ["engineer", "developer", "architect", "programmer", "software", "backend", "frontend", "full stack", "sde"]
        people = [p for p in self.people if any(word in p.role.lower() for word in keywords)]
        return sorted(people, key=lambda p: (-p.seniority_score, p.full_name.lower()))

    def interns(self):
        keywords = ["intern", "student", "trainee", "graduate"]
        people = [p for p in self.people if any(word in p.role.lower() for word in keywords)]
        return sorted(people, key=lambda p: (-p.seniority_score, p.full_name.lower()))

    ###########################################################################
    # Sorting
    ###########################################################################

    def sort_people(self, people: List[Person], by: str = "score", reverse: bool = True):
        if by == "name":
            return sorted(people, key=lambda p: p.full_name.lower(), reverse=reverse)
        if by == "company":
            return sorted(people, key=lambda p: p.normalized_company.lower(), reverse=reverse)
        if by == "role":
            return sorted(people, key=lambda p: p.normalized_role.lower(), reverse=reverse)
        if by == "date":
            return sorted(people, key=lambda p: p.connected_on or datetime.min, reverse=reverse)
        return sorted(people, key=lambda p: (p.seniority_score, p.full_name.lower()), reverse=reverse)

    ###########################################################################
    # Dashboard
    ###########################################################################

    def dashboard_summary(self):
        return {
            "connections": len(self.people),
            "companies": len(self.company_map),
            "roles": len(self.role_map),
            "recruiters": len(self.recruiters()),
            "founders": len(self.founders()),
            "executives": len(self.executives()),
            "managers": len(self.managers()),
            "engineers": len(self.engineers()),
            "interns": len(self.interns())
        }

    ###########################################################################
    # Export
    ###########################################################################

    def export_people(self, people: List[Person], output_file: str):
        rows = []
        for person in people:
            rows.append({
                "Name": person.full_name,
                "Company": person.company,
                "Normalized Company": person.normalized_company,
                "Role": person.role,
                "Normalized Role": person.normalized_role,
                "Score": person.seniority_score,
                "Profile URL": person.profile_url,
                "Email": person.email,
                "Connected On": person.connected_on.strftime("%d %b %Y") if person.connected_on else ""
            })
        
        pd.DataFrame(rows).to_csv(output_file, index=False, encoding="utf-8")

    ###########################################################################
    # Profile Helpers
    ###########################################################################

    @staticmethod
    def open_profile(person):
        return person.profile_url

    @staticmethod
    def linkedin_message_link(person):
        if not person.profile_url:
            return ""
        url = person.profile_url.rstrip("/")
        return f"{url}/overlay/contact-info/"

    ###########################################################################
    # Initialization
    ###########################################################################

    def initialize(self, csv_path: str):
        logger.info("=" * 70)
        logger.info("INITIALIZING ENGINE")
        
        self.load_csv(csv_path)
        self.build_indexes()
        self.generate_statistics()
        self.search_cache.clear()
        
        logger.info("Initialization Complete")
        logger.info(f"Connections: {len(self.people)}")
        logger.info(f"Companies: {len(self.company_map)}")
        logger.info(f"Roles: {len(self.role_map)}")
        logger.info("=" * 70)
        
        return self


###############################################################################
# Singleton
###############################################################################

engine = LinkedInCategorizer()

###############################################################################
# Optional CLI Test
###############################################################################

if __name__ == "__main__":
    csv = "connections.csv"
    if Path(csv).exists():
        engine.initialize(csv)
        print()
        print(f"Connections: {engine.total_people()}")
        print(f"Companies: {engine.total_companies()}")
        print(f"Roles: {engine.total_roles()}")
        print()
        print("Top 10 Companies")
        for company in engine.top_companies(10):
            print(f"{company['company']} - {company['count']}")
    else:
        print("connections.csv not found.")