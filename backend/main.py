from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os
from dotenv import load_dotenv
import openai
from datetime import datetime, timedelta
import json

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Essay AI API",
    description="AI-powered essay writing and grading platform",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Initialize OpenAI
openai.api_key = os.getenv("OPENAI_API_KEY")

# Pydantic models


class UserLogin(BaseModel):
    email: str
    password: str


class UserRegister(BaseModel):
    email: str
    password: str
    name: str
    school: Optional[str] = None
    role: str = "student"  # student or teacher


class AssignmentCreate(BaseModel):
    title: str
    description: str
    due_date: str
    subject: str
    max_grade: int = 100
    word_count: int = 1000


class EssaySubmit(BaseModel):
    assignment_id: str
    title: str
    content: str


class RubricScore(BaseModel):
    thesis: Dict[str, Any]
    evidence: Dict[str, Any]
    organization: Dict[str, Any]
    grammar: Dict[str, Any]
    style: Dict[str, Any]


class AISuggestions(BaseModel):
    strengths: List[str]
    improvements: List[str]
    specific_corrections: List[Dict[str, Any]]


class EssayFeedback(BaseModel):
    essay_id: str
    grade: int
    max_grade: int
    rubric_scores: RubricScore
    ai_suggestions: AISuggestions
    learning_resources: List[Dict[str, str]]


class BrainstormRequest(BaseModel):
    prompt: Optional[str] = None  # topic or guidance from the user
    style: Optional[str] = None  # academic, persuasive, narrative
    target_length_words: Optional[int] = 800
    outline_depth: Optional[int] = 2  # levels of outline detail
    num_thesis_options: Optional[int] = 3


class OutlineSection(BaseModel):
    title: str
    bullets: List[str]


class BrainstormResponse(BaseModel):
    thesis_options: List[str]
    outline: List[OutlineSection]
    research_queries: List[str]
    writing_tips: List[str]


# Mock database (in production, use PostgreSQL)
users_db = {}
assignments_db = {}
essays_db = {}

# Authentication functions


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    # In production, implement proper JWT token validation
    _ = credentials.credentials
    # For demo purposes, accept any token
    return {"user_id": "demo_user", "role": "student"}

# AI Services


class AIService:
    @staticmethod
    async def analyze_essay(content: str, rubric: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze essay using AI and return detailed feedback"""
        try:
            prompt = f"""
            Analyze this essay and provide detailed feedback based on the following rubric:
            
            Essay Content:
            {content}
            
            Rubric Categories:
            - Thesis: Clear, specific, and well-positioned (20 points)
            - Evidence: Strong supporting evidence and examples (20 points)
            - Organization: Clear structure and logical flow (20 points)
            - Grammar: Correct grammar and mechanics (20 points)
            - Style: Appropriate tone and varied sentence structure (20 points)
            
            Provide:
            1. Scores for each category (0-20)
            2. Specific feedback for each category
            3. Overall strengths
            4. Areas for improvement
            5. Specific corrections with explanations
            6. Learning resources recommendations
            
            Return as JSON format.
            """

            response = await openai.ChatCompletion.acreate(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=2000,
                temperature=0.3
            )

            # Parse AI response and structure feedback (currently unused; using mock)
            _ = response.choices[0].message.content

            # For demo purposes, return structured mock data
            return {
                "rubric_scores": {
                    "thesis": {"score": 18, "max_score": 20, "feedback": "Clear thesis with room for more specificity"},
                    "evidence": {"score": 15, "max_score": 20, "feedback": "Good examples but need more recent data"},
                    "organization": {"score": 17, "max_score": 20, "feedback": "Well-structured with minor flow issues"},
                    "grammar": {"score": 16, "max_score": 20, "feedback": "Generally correct with some minor errors"},
                    "style": {"score": 19, "max_score": 20, "feedback": "Excellent writing style and tone"}
                },
                "ai_suggestions": {
                    "strengths": [
                        "Clear and compelling thesis statement",
                        "Good use of evidence and examples",
                        "Appropriate academic tone"
                    ],
                    "improvements": [
                        "Add more recent statistics",
                        "Include counterarguments",
                        "Strengthen transitions"
                    ],
                    "specific_corrections": [
                        {
                            "type": "grammar",
                            "original": "The data shows that climate change effects are severe.",
                            "suggestion": "The data shows that climate change affects are severe.",
                            "explanation": "Use 'affects' (verb) instead of 'effects' (noun)",
                            "severity": "medium"
                        }
                    ]
                },
                "learning_resources": [
                    {
                        "title": "How to Write Strong Thesis Statements",
                        "description": "Learn techniques for crafting compelling thesis statements",
                        "url": "#",
                        "type": "article"
                    }
                ]
            }

        except Exception as e:
            print(f"AI analysis error: {e}")
            # Return default feedback if AI fails
            return {
                "rubric_scores": {
                    "thesis": {"score": 15, "max_score": 20, "feedback": "Analysis unavailable"},
                    "evidence": {"score": 15, "max_score": 20, "feedback": "Analysis unavailable"},
                    "organization": {"score": 15, "max_score": 20, "feedback": "Analysis unavailable"},
                    "grammar": {"score": 15, "max_score": 20, "feedback": "Analysis unavailable"},
                    "style": {"score": 15, "max_score": 20, "feedback": "Analysis unavailable"}
                },
                "ai_suggestions": {
                    "strengths": ["Essay submitted successfully"],
                    "improvements": ["AI analysis temporarily unavailable"],
                    "specific_corrections": []
                },
                "learning_resources": []
            }

    @staticmethod
    async def brainstorm(prompt_text: Optional[str], style: Optional[str], target_length_words: Optional[int], outline_depth: Optional[int], num_thesis_options: Optional[int]) -> Dict[str, Any]:
        try:
            style_text = style or "academic"
            target_words = target_length_words or 800
            depth = outline_depth or 2
            thesis_n = num_thesis_options or 3

            system_prompt = (
                "You are an expert writing coach. Generate concise, practical brainstorming outputs. "
                "Return ONLY JSON."
            )
            user_prompt = f"""
Generate thesis options and an outline for an essay.
Input prompt/topic: {prompt_text or 'N/A'}
Desired style: {style_text}
Target length (words): {target_words}
Outline depth levels: {depth}
Number of thesis options: {thesis_n}

Return JSON with keys: thesis_options (array of strings), outline (array of sections; each section has title and bullets array), research_queries (array of strings), writing_tips (array of strings). Keep bullets short and specific.
"""

            # Try OpenAI; if fails, return deterministic fallback
            try:
                response = await openai.ChatCompletion.acreate(
                    model="gpt-4",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    max_tokens=800,
                    temperature=0.4,
                )
                content = response.choices[0].message.content
                # Attempt to parse JSON; if parsing fails, proceed to fallback
                parsed = None
                try:
                    parsed = json.loads(content)
                except Exception:
                    parsed = None

                if isinstance(parsed, dict) and all(k in parsed for k in ["thesis_options", "outline", "research_queries", "writing_tips"]):
                    return parsed
            except Exception as e:
                print(f"Brainstorm OpenAI error: {e}")

            # Fallback deterministic structure
            topic = prompt_text or "General topic"
            return {
                "thesis_options": [
                    f"{topic}: A nuanced evaluation of causes and solutions",
                    f"{topic}: Balancing evidence and ethics in modern discourse",
                    f"{topic}: Why targeted policy and education matter",
                ],
                "outline": [
                    {"title": "Introduction", "bullets": [
                        "Hook with relevant stat", "Define scope", "Preview thesis"]},
                    {"title": "Background", "bullets": [
                        "Key terms", "Brief history", "Current context"]},
                    {"title": "Argument 1", "bullets": [
                        "Main claim", "Supporting evidence", "Counterpoint + rebuttal"]},
                    {"title": "Argument 2", "bullets": [
                        "Main claim", "Supporting evidence", "Implications"]},
                    {"title": "Conclusion", "bullets": [
                        "Synthesize insights", "Limitations", "Call to action"]},
                ],
                "research_queries": [
                    f"{topic} recent peer-reviewed studies",
                    f"{topic} statistics last 5 years",
                    f"case studies {topic} policy outcomes",
                ],
                "writing_tips": [
                    "State a precise, arguable thesis by end of intro",
                    "Use topic sentences that mirror thesis structure",
                    "Integrate evidence with context + analysis, not quotes alone",
                    "Conclude by synthesis, not summary",
                ],
            }
        except Exception as e:
            print(f"Brainstorm error: {e}")
            # Fall through to deterministic fallback
            topic = prompt_text or "General topic"
            return {
                "thesis_options": [
                    f"{topic}: A nuanced evaluation of causes and solutions",
                    f"{topic}: Balancing evidence and ethics in modern discourse",
                    f"{topic}: Why targeted policy and education matter",
                ],
                "outline": [
                    {"title": "Introduction", "bullets": [
                        "Hook with relevant stat", "Define scope", "Preview thesis"]},
                    {"title": "Background", "bullets": [
                        "Key terms", "Brief history", "Current context"]},
                    {"title": "Argument 1", "bullets": [
                        "Main claim", "Supporting evidence", "Counterpoint + rebuttal"]},
                    {"title": "Argument 2", "bullets": [
                        "Main claim", "Supporting evidence", "Implications"]},
                    {"title": "Conclusion", "bullets": [
                        "Synthesize insights", "Limitations", "Call to action"]},
                ],
                "research_queries": [
                    f"{topic} recent peer-reviewed studies",
                    f"{topic} statistics last 5 years",
                    f"case studies {topic} policy outcomes",
                ],
                "writing_tips": [
                    "State a precise, arguable thesis by end of intro",
                    "Use topic sentences that mirror thesis structure",
                    "Integrate evidence with context + analysis, not quotes alone",
                    "Conclude by synthesis, not summary",
                ],
            }

# API Routes


@app.get("/")
async def root():
    return {"message": "Essay AI API is running"}


@app.post("/auth/login")
async def login(user_data: UserLogin):
    """User login endpoint"""
    # In production, implement proper authentication
    return {
        "access_token": "demo_token",
        "token_type": "bearer",
        "user": {
            "id": "demo_user",
            "email": user_data.email,
            "role": "student"
        }
    }


@app.post("/auth/register")
async def register(user_data: UserRegister):
    """User registration endpoint"""
    # In production, implement proper user creation
    return {
        "access_token": "demo_token",
        "token_type": "bearer",
        "user": {
            "id": "demo_user",
            "email": user_data.email,
            "role": user_data.role
        }
    }


@app.get("/assignments")
async def get_assignments(current_user: dict = Depends(get_current_user)):
    """Get assignments for current user"""
    # Mock data - in production, fetch from database
    assignments = [
        {
            "id": "1",
            "title": "Argumentative Essay: Climate Change",
            "description": "Write a 1000-word argumentative essay on climate change solutions",
            "due_date": "2024-01-15",
            "subject": "English",
            "max_grade": 100,
            "word_count": 1000,
            "status": "active"
        }
    ]
    return assignments


@app.post("/assignments")
async def create_assignment(
    assignment: AssignmentCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create new assignment (teacher only)"""
    if current_user["role"] != "teacher":
        raise HTTPException(
            status_code=403, detail="Only teachers can create assignments")

    assignment_id = str(len(assignments_db) + 1)
    assignments_db[assignment_id] = {
        "id": assignment_id,
        **assignment.dict(),
        "created_at": datetime.now().isoformat(),
        "created_by": current_user["user_id"]
    }

    return {"id": assignment_id, "message": "Assignment created successfully"}


@app.post("/essays")
async def submit_essay(
    essay: EssaySubmit,
    current_user: dict = Depends(get_current_user)
):
    """Submit essay for grading"""
    essay_id = str(len(essays_db) + 1)

    # Store essay
    essays_db[essay_id] = {
        "id": essay_id,
        "assignment_id": essay.assignment_id,
        "title": essay.title,
        "content": essay.content,
        "student_id": current_user["user_id"],
        "submitted_at": datetime.now().isoformat(),
        "status": "submitted"
    }

    return {"id": essay_id, "message": "Essay submitted successfully"}


@app.get("/essays/{essay_id}/feedback")
async def get_essay_feedback(
    essay_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get AI-generated feedback for an essay"""
    if essay_id not in essays_db:
        raise HTTPException(status_code=404, detail="Essay not found")

    essay = essays_db[essay_id]

    # Generate AI feedback
    ai_service = AIService()
    feedback_data = await ai_service.analyze_essay(essay["content"], {})

    # Calculate overall grade
    total_score = sum(category["score"]
                      for category in feedback_data["rubric_scores"].values())
    max_score = sum(category["max_score"]
                    for category in feedback_data["rubric_scores"].values())
    grade = int((total_score / max_score) * 100)

    feedback = EssayFeedback(
        essay_id=essay_id,
        grade=grade,
        max_grade=100,
        rubric_scores=RubricScore(**feedback_data["rubric_scores"]),
        ai_suggestions=AISuggestions(**feedback_data["ai_suggestions"]),
        learning_resources=feedback_data["learning_resources"]
    )

    return feedback.dict()


@app.post("/essays/{essay_id}/brainstorm", response_model=BrainstormResponse)
async def brainstorm_essay(
    essay_id: str,
    req: BrainstormRequest,
    current_user: dict = Depends(get_current_user)
):
    """Generate thesis options and an outline for an essay draft."""
    if essay_id not in essays_db:
        raise HTTPException(status_code=404, detail="Essay not found")

    data = await AIService.brainstorm(
        prompt_text=req.prompt,
        style=req.style,
        target_length_words=req.target_length_words,
        outline_depth=req.outline_depth,
        num_thesis_options=req.num_thesis_options,
    )

    # Normalize outline into OutlineSection objects
    outline_sections: List[OutlineSection] = []
    for section in data.get("outline", []):
        title = section.get("title") if isinstance(
            section, dict) else str(section)
        bullets = section.get("bullets", []) if isinstance(
            section, dict) else []
        outline_sections.append(OutlineSection(title=title, bullets=bullets))

    return BrainstormResponse(
        thesis_options=data.get("thesis_options", []),
        outline=outline_sections,
        research_queries=data.get("research_queries", []),
        writing_tips=data.get("writing_tips", []),
    )


@app.get("/teacher/essays")
async def get_teacher_essays(current_user: dict = Depends(get_current_user)):
    """Get all essays for teacher grading"""
    if current_user["role"] != "teacher":
        raise HTTPException(
            status_code=403, detail="Only teachers can access this endpoint")

    # Mock data - in production, fetch from database
    essays = [
        {
            "id": "1",
            "student_name": "John Smith",
            "assignment_title": "Argumentative Essay: Climate Change",
            "submitted_date": "2024-01-14",
            "status": "pending",
            "ai_score": 85,
            "max_grade": 100
        }
    ]
    return essays


@app.get("/teacher/analytics/{assignment_id}")
async def get_assignment_analytics(
    assignment_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get analytics for a specific assignment"""
    if current_user["role"] != "teacher":
        raise HTTPException(
            status_code=403, detail="Only teachers can access analytics")

    # Mock analytics data
    analytics = {
        "assignment_id": assignment_id,
        "total_students": 25,
        "submitted_count": 20,
        "graded_count": 15,
        "average_grade": 82,
        "common_issues": [
            "Weak thesis statements",
            "Insufficient evidence",
            "Grammar errors"
        ],
        "grade_distribution": {
            "A": 5,
            "B": 8,
            "C": 2,
            "D": 0,
            "F": 0
        }
    }

    return analytics

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
