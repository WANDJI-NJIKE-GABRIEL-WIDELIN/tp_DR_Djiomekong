from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Count, Avg, Sum, Q, F
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.http import HttpResponse
from datetime import timedelta, date
from dateutil.relativedelta import relativedelta
import json
import csv
from statistics import mean

from accounts.models import Student, Teacher
from attendance.models import StudentAttendance
from assessment.models import Assessment
from academic.models import Class
# from finance.models import Transaction # Assuming finance app exists or will exist


def is_admin(user):
    return user.is_superuser or user.profile.user_type == 'admin'
