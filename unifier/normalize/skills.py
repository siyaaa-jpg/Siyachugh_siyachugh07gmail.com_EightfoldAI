"""Skill canonicalization (e.g. 'JS' / 'javascript' -> 'JavaScript')."""
from __future__ import annotations

from typing import Optional

_CANON = {
    # --- Languages ---
    "js": "JavaScript", "javascript": "JavaScript", "ecmascript": "JavaScript",
    "ts": "TypeScript", "typescript": "TypeScript",
    "py": "Python", "python": "Python", "python3": "Python",
    "golang": "Go", "go": "Go",
    "java": "Java",
    "c++": "C++", "cpp": "C++", "c#": "C#", "csharp": "C#",
    "ruby": "Ruby", "rb": "Ruby",
    "rust": "Rust",
    "swift": "Swift",
    "kotlin": "Kotlin", "kt": "Kotlin",
    "scala": "Scala",
    "r": "R",
    "php": "PHP",
    "sql": "SQL", "html": "HTML", "css": "CSS",
    # --- Frameworks & Libraries ---
    "reactjs": "React", "react.js": "React", "react": "React",
    "node": "Node.js", "nodejs": "Node.js", "node.js": "Node.js",
    "vue": "Vue.js", "vuejs": "Vue.js", "vue.js": "Vue.js",
    "angular": "Angular", "angularjs": "Angular",
    "rails": "Ruby on Rails", "ror": "Ruby on Rails", "ruby on rails": "Ruby on Rails",
    "django": "Django", "flask": "Flask", "fastapi": "FastAPI",
    "spring": "Spring", "spring boot": "Spring Boot",
    # --- AI / ML ---
    "ml": "Machine Learning", "machine learning": "Machine Learning",
    "tensorflow": "TensorFlow", "tf": "TensorFlow",
    "pytorch": "PyTorch", "torch": "PyTorch",
    # --- Databases ---
    "postgres": "PostgreSQL", "postgresql": "PostgreSQL", "psql": "PostgreSQL",
    "redis": "Redis",
    "mongodb": "MongoDB", "mongo": "MongoDB",
    "elasticsearch": "Elasticsearch", "elastic": "Elasticsearch",
    "mysql": "MySQL",
    # --- APIs & protocols ---
    "graphql": "GraphQL",
    "rest": "REST", "restful": "REST",
    # --- Cloud & infra ---
    "aws": "AWS", "amazon web services": "AWS",
    "gcp": "GCP", "google cloud": "GCP",
    "k8s": "Kubernetes", "kubernetes": "Kubernetes",
    "docker": "Docker", "git": "Git",
    "terraform": "Terraform",
    "ansible": "Ansible",
    "ci/cd": "CI/CD", "cicd": "CI/CD",
    "linux": "Linux",
    "nginx": "Nginx",
    "apache kafka": "Kafka", "kafka": "Kafka",
    # --- Methodologies & practices ---
    "agile": "Agile", "scrum": "Agile",
    "devops": "DevOps",
    "microservices": "Microservices",
    # --- Soft / architectural skills ---
    "distributed systems": "Distributed Systems",
    "system design": "System Design", "leadership": "Leadership",
}


def canonical_skill(raw) -> Optional[str]:
    if not raw:
        return None
    key = str(raw).strip().lower()
    if not key:
        return None
    if key in _CANON:
        return _CANON[key]
    # Fallback: keep acronyms uppercase, otherwise Title Case
    s = str(raw).strip()
    return s if s.isupper() else s.title()
