
import pandas as pd
import re

SOLUTION_RULES = {
    "Next Generation Firewall": {
        "product": "FortiGate",
        "signals": [
            "firewall", "router", "network",
            "data center", "datacenter", "branch"
        ],
        "personas": [
            "Network Head", "IT Head", "CISO",
            "Network Security Architect"
        ]
    },
    "Endpoint Security": {
        "product": "FortiEDR",
        "signals": [
            "laptop", "desktop", "windows",
            "endpoint", "workstation"
        ],
        "personas": [
            "CISO", "IT Manager", "Endpoint Security Head"
        ]
    },
    "Secure Access Service Edge": {
        "product": "FortiSASE",
        "signals": [
            "remote work", "vpn", "hybrid work",
            "distributed workforce", "branch"
        ],
        "personas": [
            "CIO", "CISO", "Network Head"
        ]
    },
    "Cloud Security": {
        "product": "FortiCNAPP",
        "signals": [
            "aws", "azure", "google cloud",
            "kubernetes", "docker", "cloud"
        ],
        "personas": [
            "Cloud Architect", "Cloud Head",
            "CISO", "DevSecOps Head"
        ]
    },
    "SOC Modernization": {
        "product": "FortiSIEM / FortiSOAR",
        "signals": [
            "siem", "soc", "splunk", "qradar",
            "security operations", "incident response"
        ],
        "personas": [
            "SOC Manager", "CISO",
            "Security Operations Head"
        ]
    },
    "Email Security": {
        "product": "FortiMail",
        "signals": [
            "exchange", "microsoft 365",
            "office 365", "google workspace", "email"
        ],
        "personas": [
            "IT Manager", "CISO", "Messaging Administrator"
        ]
    },
    "OT Security": {
        "product": "Fortinet OT Security",
        "signals": [
            "manufacturing", "scada", "plc",
            "industrial", "factory", "automation"
        ],
        "personas": [
            "OT Security Head", "Plant IT Head",
            "Automation Head", "CISO"
        ]
    },
    "Web Application Security": {
        "product": "FortiWeb",
        "signals": [
            "web application", "ecommerce",
            "web server", "api gateway", "nginx"
        ],
        "personas": [
            "Application Security Head",
            "CTO", "DevSecOps Head"
        ]
    },
    "Network Access Control": {
        "product": "FortiNAC",
        "signals": [
            "switch", "wireless", "wifi",
            "iot", "campus", "byod"
        ],
        "personas": [
            "Network Head", "IT Infrastructure Head",
            "Network Security Architect"
        ]
    }
}


def recommend_solutions(
    company,
    technologies="",
    industry="",
    purchases=""
):
    evidence = " ".join([
        str(technologies),
        str(industry),
        str(purchases)
    ]).lower()

    results = []

    for solution, rule in SOLUTION_RULES.items():

        matches = [
            signal for signal in rule["signals"]
            if re.search(
                r"\b" + re.escape(signal) + r"\b",
                evidence
            )
        ]

        if not matches:
            continue

        score = min(95, 30 + len(matches) * 15)

        results.append({
            "Company": company,
            "Solution": solution,
            "Product": rule["product"],
            "Opportunity Score": score,
            "Priority": (
                "High" if score >= 75
                else "Medium" if score >= 50
                else "Low"
            ),
            "Evidence": ", ".join(matches),
            "Recommended Personas": ", ".join(
                rule["personas"]
            ),
            "Prediction Type": "Rule-based hypothesis"
        })

    columns = [
        "Company", "Solution", "Product",
        "Opportunity Score", "Priority", "Evidence",
        "Recommended Personas", "Prediction Type"
    ]

    df = pd.DataFrame(results, columns=columns)

    return df.sort_values(
        "Opportunity Score",
        ascending=False
    )


def recommend_personas(opportunities, existing_titles):

    existing_titles = [
        str(title).lower()
        for title in existing_titles
    ]

    results = []

    for _, row in opportunities.iterrows():

        for persona in row[
            "Recommended Personas"
        ].split(", "):

            available = any(
                persona.lower() in title
                for title in existing_titles
            )

            results.append({
                "Company": row["Company"],
                "Persona": persona,
                "Relevant Solution": row["Solution"],
                "Priority Score": row["Opportunity Score"],
                "Status": (
                    "Existing Lead"
                    if available
                    else "New Persona to Prospect"
                )
            })

    return pd.DataFrame(results)
