"""Maintainable, categorized technical skills dictionary with aliases.

To add a new skill:
1. Choose the appropriate category key (or add a new one).
2. Add `"Canonical Display Name": ["alias 1", "alias 2", ...]`.
   Matching is case-insensitive and uses smart word/symbol boundaries.
"""

from typing import Dict, List

SKILLS_BY_CATEGORY: Dict[str, Dict[str, List[str]]] = {
    "Programming Languages": {
        "Python": ["python", "python3", "py"],
        "Java": ["java", "core java", "java ee", "jdk"],
        "C": ["c programming", "ansi c", "c language"],
        "C++": ["c++", "cpp", "c/c++"],
        "C#": ["c#", "c sharp", "csharp"],
        "JavaScript": ["javascript", "js", "ecmascript", "es6"],
        "TypeScript": ["typescript", "ts"],
        "Go": ["golang", "go language"],
        "Rust": ["rust", "rustlang"],
        "Kotlin": ["kotlin"],
        "Swift": ["swift"],
        "PHP": ["php"],
        "Ruby": ["ruby"],
        "R": ["r programming", "r language", "rstudio"],
        "Scala": ["scala"],
        "SQL": ["sql", "structured query language", "t-sql", "pl/sql"],
        "Bash/Shell": ["bash", "shell scripting", "shell script", "powershell"],
    },
    "Web & Frontend": {
        "HTML": ["html", "html5"],
        "CSS": ["css", "css3", "scss", "sass"],
        "React": ["react", "react.js", "reactjs"],
        "Angular": ["angular", "angularjs"],
        "Vue.js": ["vue", "vue.js", "vuejs"],
        "Next.js": ["next.js", "nextjs"],
        "Bootstrap": ["bootstrap", "bootstrap 5", "bootstrap5"],
        "Tailwind CSS": ["tailwind", "tailwind css", "tailwindcss"],
        "Redux": ["redux", "redux toolkit"],
        "jQuery": ["jquery"],
        "REST API": ["rest api", "restful api", "rest apis", "restful apis", "restful"],
        "GraphQL": ["graphql"],
    },
    "Backend & Frameworks": {
        "Flask": ["flask", "flask-sqlalchemy", "flask-wtf"],
        "Django": ["django", "django rest framework", "drf"],
        "FastAPI": ["fastapi"],
        "Node.js": ["node.js", "nodejs", "node js"],
        "Express.js": ["express", "express.js", "expressjs"],
        "Spring Boot": ["spring boot", "springboot", "spring framework"],
        "ASP.NET": ["asp.net", ".net core", "dotnet"],
        "Microservices": ["microservices", "microservice"],
        "WebSockets": ["websocket", "websockets", "socket.io"],
    },
    "Databases": {
        "MySQL": ["mysql"],
        "PostgreSQL": ["postgresql", "postgres"],
        "MongoDB": ["mongodb", "mongo db"],
        "SQLite": ["sqlite", "sqlite3"],
        "Redis": ["redis"],
        "Oracle DB": ["oracle db", "oracle database", "oracle sql"],
        "SQL Server": ["sql server", "ms sql", "mssql"],
        "Firebase": ["firebase", "firestore"],
        "Elasticsearch": ["elasticsearch", "elastic search"],
        "DBMS": ["dbms", "database management system", "database management systems", "rdbms"],
    },
    "AI, ML & Data Science": {
        "Machine Learning": ["machine learning", "ml"],
        "Deep Learning": ["deep learning", "dl"],
        "NLP": ["nlp", "natural language processing"],
        "Computer Vision": ["computer vision", "opencv"],
        "TensorFlow": ["tensorflow", "tf"],
        "PyTorch": ["pytorch"],
        "Keras": ["keras"],
        "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
        "Pandas": ["pandas"],
        "NumPy": ["numpy"],
        "Matplotlib": ["matplotlib"],
        "Seaborn": ["seaborn"],
        "Data Analysis": ["data analysis", "data analytics", "exploratory data analysis", "eda"],
        "Data Visualization": ["data visualization", "data viz"],
        "Power BI": ["power bi", "powerbi"],
        "Tableau": ["tableau"],
        "Feature Engineering": ["feature engineering"],
        "LLMs & GenAI": ["llm", "llms", "large language model", "large language models", "generative ai", "genai"],
        "Prompt Engineering": ["prompt engineering"],
    },
    "CS Fundamentals": {
        "Data Structures": ["data structures", "data structure", "dsa"],
        "Algorithms": ["algorithms", "algorithm", "algorithmic", "dsa"],
        "Operating Systems": ["operating systems", "operating system"],
        "Computer Networks": ["computer networks", "computer networking", "networking"],
        "OOP": ["oop", "object oriented programming", "object-oriented programming", "oops"],
        "System Design": ["system design", "low level design", "high level design"],
        "Software Engineering": ["software engineering", "sdlc"],
    },
    "Cloud, DevOps & Tools": {
        "Git": ["git", "version control"],
        "GitHub": ["github"],
        "GitLab": ["gitlab"],
        "Docker": ["docker", "containerization"],
        "Kubernetes": ["kubernetes", "k8s"],
        "AWS": ["aws", "amazon web services"],
        "Azure": ["azure", "microsoft azure"],
        "Google Cloud": ["google cloud", "gcp", "google cloud platform"],
        "Linux": ["linux", "ubuntu", "unix"],
        "CI/CD": ["ci/cd", "cicd", "continuous integration", "continuous deployment"],
        "Jenkins": ["jenkins"],
        "Terraform": ["terraform"],
        "Nginx": ["nginx"],
        "Postman": ["postman"],
        "Jira": ["jira"],
        "Agile": ["agile", "scrum", "kanban"],
        "Unit Testing": ["unit testing", "unit tests", "pytest", "unittest", "jest"],
    },
}


def get_flat_skills_map() -> Dict[str, List[str]]:
    """Return a flat dict of canonical skill -> aliases."""
    flat: Dict[str, List[str]] = {}
    for category_skills in SKILLS_BY_CATEGORY.values():
        flat.update(category_skills)
    return flat


def get_skill_category_map() -> Dict[str, str]:
    """Return a mapping of canonical skill -> category name."""
    mapping: Dict[str, str] = {}
    for category, category_skills in SKILLS_BY_CATEGORY.items():
        for skill in category_skills:
            mapping[skill] = category
    return mapping
