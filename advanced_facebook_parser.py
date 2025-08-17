#!/usr/bin/env python3
"""
Advanced Facebook Profile Parser
Extracts comprehensive profile data from Facebook HTML pages using multiple parsing strategies
Handles both mobile and desktop Facebook pages with rich JSON data extraction

Features:
- Extracts name from title tag
- Parses JSON embedded data for profile fields
- Extracts work, education, location, and relationship info
- Builds comprehensive Raw_About_Text
- Fallback to HTML text parsing if JSON fails
"""

import json
import re
import html
from pathlib import Path
from typing import Dict, List, Optional, Any
from bs4 import BeautifulSoup


class AdvancedFacebookParser:
    def __init__(self):
        self.profile_fields = {
            'work': [],
            'education': [],
            'current_city': [],
            'hometown': [],
            'relationship': []
        }
    
    def parse_html_file(self, html_file_path: str) -> Dict[str, str]:
        """Parse a Facebook HTML file and extract comprehensive profile data"""
        try:
            with open(html_file_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
            return self.parse_html_content(html_content)
        except Exception as e:
            print(f"❌ Error reading file {html_file_path}: {e}")
            return self._empty_profile()
    
    def parse_html_content(self, html_content: str) -> Dict[str, str]:
        """Parse Facebook HTML content and extract profile data"""
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Reset profile fields for this parse
            self.profile_fields = {
                'work': [], 'education': [], 'current_city': [], 
                'hometown': [], 'relationship': []
            }
            
            # Extract name from title
            name = self._extract_name(soup)
            
            # Try JSON extraction first (most accurate)
            json_success = self._extract_from_json(soup)
            
            # Fallback to HTML parsing if JSON extraction failed
            if not json_success:
                self._extract_from_html(soup)
            
            # Build comprehensive profile data
            profile_data = self._build_profile_data(name)
            
            print(f"🎯 Parsed successfully: {name}")
            print(f"   📊 Found: Work({len(self.profile_fields['work'])}), Education({len(self.profile_fields['education'])}), Location({len(self.profile_fields['current_city']) + len(self.profile_fields['hometown'])})")
            
            return profile_data
            
        except Exception as e:
            print(f"❌ Parse error: {e}")
            return self._empty_profile()
    
    def _extract_name(self, soup: BeautifulSoup) -> str:
        """Extract name from title tag"""
        try:
            title = soup.find('title')
            if title and title.text:
                name = title.text.strip()
                # Remove " - Facebook" suffix if present
                if " - Facebook" in name:
                    name = name.replace(" - Facebook", "")
                return name
            return ""
        except:
            return ""
    
    def _extract_from_json(self, soup: BeautifulSoup) -> bool:
        """Extract profile data from embedded JSON in script tags"""
        try:
            # Find all script tags with JSON content
            json_scripts = soup.find_all('script', {'type': 'application/json'})
            
            for script in json_scripts:
                if not script.string:
                    continue
                
                try:
                    # Parse the JSON content
                    data = json.loads(script.string)
                    self._parse_json_recursively(data)
                except json.JSONDecodeError:
                    continue
            
            # Return True if we found any profile data
            total_fields = sum(len(v) for v in self.profile_fields.values())
            return total_fields > 0
            
        except Exception as e:
            print(f"⚠️  JSON extraction error: {e}")
            return False
    
    def _parse_json_recursively(self, data: Any) -> None:
        """Recursively parse JSON data to find profile fields"""
        if isinstance(data, dict):
            # Check for profile field patterns
            if 'field_type' in data and 'title' in data:
                self._extract_profile_field(data)
            
            # Check for text patterns that might be profile data
            if 'text' in data and isinstance(data['text'], str):
                self._extract_from_text_field(data['text'])
            
            # Recurse into nested objects
            for value in data.values():
                self._parse_json_recursively(value)
                
        elif isinstance(data, list):
            # Recurse into list items
            for item in data:
                self._parse_json_recursively(item)
    
    def _extract_profile_field(self, field_data: Dict) -> None:
        """Extract specific profile field from JSON data"""
        try:
            field_type = field_data.get('field_type', '')
            title_data = field_data.get('title', {})
            
            if isinstance(title_data, dict) and 'text' in title_data:
                text = title_data['text']
                
                # Map field types to our categories
                if field_type in ['work', 'job']:
                    self.profile_fields['work'].append(text)
                elif field_type == 'education':
                    self.profile_fields['education'].append(text)
                elif field_type == 'current_city':
                    self.profile_fields['current_city'].append(text)
                elif field_type == 'hometown':
                    self.profile_fields['hometown'].append(text)
                elif field_type in ['relationship', 'family']:
                    self.profile_fields['relationship'].append(text)
                
        except Exception:
            pass
    
    def _extract_from_text_field(self, text: str) -> None:
        """Extract profile data from text fields using pattern matching"""
        try:
            # Work patterns
            if re.search(r'^(Works? at|Affiliate at|Employee at|Manager at|Director at|CEO at|Founder at)', text, re.IGNORECASE):
                if text not in self.profile_fields['work']:
                    self.profile_fields['work'].append(text)
            
            elif re.search(r'^(Past:|Former:|Previously at)', text, re.IGNORECASE):
                if text not in self.profile_fields['work']:
                    self.profile_fields['work'].append(text)
            
            # Education patterns
            elif re.search(r'^(Studied|Student at|Graduated from|Attended|Studies)', text, re.IGNORECASE):
                if text not in self.profile_fields['education']:
                    self.profile_fields['education'].append(text)
            
            elif re.search(r'^(Attended from|Class of)', text, re.IGNORECASE):
                if text not in self.profile_fields['education']:
                    self.profile_fields['education'].append(text)
            
            # Location patterns
            elif re.search(r'^(Lives in|Currently in|Based in)', text, re.IGNORECASE):
                if text not in self.profile_fields['current_city']:
                    self.profile_fields['current_city'].append(text)
            
            elif re.search(r'^(From|Originally from|Born in)', text, re.IGNORECASE):
                if text not in self.profile_fields['hometown']:
                    self.profile_fields['hometown'].append(text)
            
            # Relationship patterns
            elif re.search(r'^(Married to|Engaged to|In a relationship with|Single|It\'s complicated)', text, re.IGNORECASE):
                if text not in self.profile_fields['relationship']:
                    self.profile_fields['relationship'].append(text)
                    
        except Exception:
            pass
    
    def _extract_from_html(self, soup: BeautifulSoup) -> None:
        """Fallback: Extract profile data from HTML content using text patterns"""
        try:
            # Get all text content
            text_content = soup.get_text()
            
            # Split into lines and process each
            lines = [line.strip() for line in text_content.split('\n') if line.strip()]
            
            for line in lines:
                # Skip very long lines (likely noise)
                if len(line) > 200:
                    continue
                
                self._extract_from_text_field(line)
                
        except Exception as e:
            print(f"⚠️  HTML fallback extraction error: {e}")
    
    def _build_profile_data(self, name: str) -> Dict[str, str]:
        """Build the final profile data dictionary"""
        
        # Extract primary fields
        company = ""
        school = ""
        university = ""
        lives_in = ""
        from_location = ""
        engaged_to = ""
        
        # Process work information
        if self.profile_fields['work']:
            # Get the first work entry as company
            first_work = self.profile_fields['work'][0]
            # Clean up work text to extract company name
            company = self._extract_company_name(first_work)
        
        # Process education information
        if self.profile_fields['education']:
            first_education = self.profile_fields['education'][0]
            if 'university' in first_education.lower() or 'college' in first_education.lower():
                university = self._extract_school_name(first_education)
            else:
                school = self._extract_school_name(first_education)
        
        # Process location information
        if self.profile_fields['current_city']:
            lives_in = self._extract_location(self.profile_fields['current_city'][0])
        
        if self.profile_fields['hometown']:
            from_location = self._extract_location(self.profile_fields['hometown'][0])
        
        # Process relationship information
        if self.profile_fields['relationship']:
            relationship_text = self.profile_fields['relationship'][0]
            if 'engaged to' in relationship_text.lower():
                engaged_to = self._extract_person_name(relationship_text)
            elif 'no relationship' in relationship_text.lower():
                engaged_to = "No relationship info to show"
        else:
            engaged_to = "No relationship info to show"
        
        # Build comprehensive Raw_About_Text
        raw_about_parts = []
        
        # Add work information
        if self.profile_fields['work']:
            raw_about_parts.extend(self.profile_fields['work'])
        else:
            raw_about_parts.append("No workplaces to show")
        
        # Add education information  
        if self.profile_fields['education']:
            raw_about_parts.extend(self.profile_fields['education'])
        else:
            raw_about_parts.append("No schools to show")
        
        # Add location information
        location_parts = []
        if self.profile_fields['current_city']:
            location_parts.extend(self.profile_fields['current_city'])
        if self.profile_fields['hometown']:
            location_parts.extend(self.profile_fields['hometown'])
        
        if location_parts:
            raw_about_parts.extend(location_parts)
        else:
            raw_about_parts.append("No places to show")
        
        # Add relationship information
        if self.profile_fields['relationship']:
            raw_about_parts.extend(self.profile_fields['relationship'])
        else:
            raw_about_parts.append("No relationship info to show")
        
        raw_about_text = " | ".join(raw_about_parts)
        
        return {
            'Name': name,
            'Company': company,
            'School': school,
            'University': university,
            'Lives_in': lives_in,
            'From': from_location,
            'Engaged_to': engaged_to,
            'Raw_About_Text': raw_about_text
        }
    
    def _extract_company_name(self, work_text: str) -> str:
        """Extract company name from work text"""
        try:
            # Pattern: "Works at Company" or "Affiliate at Company"
            patterns = [
                r'(?:Works? at|Affiliate at|Employee at|Manager at|Director at|CEO at|Founder at)\s+(.+)',
                r'Past:\s*(.+)',
                r'Former[ly]*\s*at\s*(.+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, work_text, re.IGNORECASE)
                if match:
                    company = match.group(1).strip()
                    # Remove trailing periods or extra info
                    company = re.sub(r'\s*\|.*$', '', company)
                    return company
            
            return work_text
        except:
            return work_text
    
    def _extract_school_name(self, education_text: str) -> str:
        """Extract school name from education text"""
        try:
            # Pattern: "Studied X at School" or "Student at School"
            patterns = [
                r'(?:Studied.*?at|Student at|Graduated from|Attended)\s+(.+)',
                r'(.+)\s+(?:Class of|from \d{4})'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, education_text, re.IGNORECASE)
                if match:
                    school = match.group(1).strip()
                    # Remove trailing periods or extra info
                    school = re.sub(r'\s*\|.*$', '', school)
                    return school
            
            return education_text
        except:
            return education_text
    
    def _extract_location(self, location_text: str) -> str:
        """Extract location from location text"""
        try:
            # Pattern: "Lives in Location" or "From Location"
            patterns = [
                r'(?:Lives in|From|Currently in|Based in|Originally from|Born in)\s+(.+)',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, location_text, re.IGNORECASE)
                if match:
                    location = match.group(1).strip()
                    return location
            
            return location_text
        except:
            return location_text
    
    def _extract_person_name(self, relationship_text: str) -> str:
        """Extract person name from relationship text"""
        try:
            # Pattern: "Engaged to Person"
            patterns = [
                r'(?:Engaged to|Married to|In a relationship with)\s+(.+)',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, relationship_text, re.IGNORECASE)
                if match:
                    person = match.group(1).strip()
                    return person
            
            return relationship_text
        except:
            return relationship_text
    
    def _empty_profile(self) -> Dict[str, str]:
        """Return empty profile data"""
        return {
            'Name': '',
            'Company': '',
            'School': '',
            'University': '',
            'Lives_in': '',
            'From': '',
            'Engaged_to': 'No relationship info to show',
            'Raw_About_Text': 'No workplaces to show | No schools to show | No places to show | No relationship info to show'
        }


def test_parser():
    """Test the parser with saved HTML files"""
    parser = AdvancedFacebookParser()
    
    # Test with Ian Sutton file
    test_file = "debug_html/ian.sutton.16.html"
    if Path(test_file).exists():
        print(f"\n🧪 Testing with {test_file}")
        result = parser.parse_html_file(test_file)
        
        print(f"\n📋 EXTRACTED PROFILE DATA:")
        for key, value in result.items():
            print(f"   {key}: {value}")
    else:
        print(f"❌ Test file {test_file} not found")


if __name__ == "__main__":
    test_parser()
