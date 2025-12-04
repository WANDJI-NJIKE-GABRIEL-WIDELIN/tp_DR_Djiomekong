from django.db import models
from django.contrib.auth.models import User


DASHBOARD_TYPES = (
    ('student_performance', 'Performance des Élèves'),
    ('attendance_analytics', 'Analytique des Présences'),
    ('teacher_effectiveness', 'Efficacité des Enseignants'),
    ('school_overview', 'Aperçu de l\'École'),
    ('financial_analytics', 'Analytique Financière'),
    ('library_analytics', 'Analytique de la Bibliothèque'),
)

VISUALIZATION_TYPES = (
    ('bar_chart', 'Graphique à Barres'),
    ('line_chart', 'Graphique Linéaire'),
    ('pie_chart', 'Graphique Circulaire'),
    ('scatter_plot', 'Nuage de Points'),
    ('heatmap', 'Carte de Chaleur'),
    ('gauge', 'Jauge'),
    ('table', 'Tableau'),
)

ALERT_THRESHOLDS = (
    ('critical', 'Critique'),
    ('warning', 'Avertissement'),
    ('normal', 'Normal'),
    ('excellent', 'Excellent'),
)


class Dashboard(models.Model):
    """Tableaux de bord analytiques"""
    dashboard_name = models.CharField(max_length=200)
    dashboard_type = models.CharField(max_length=50, choices=DASHBOARD_TYPES)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='dashboards')
    layout_config = models.JSONField(default=dict)
    filters = models.JSONField(default=dict)
    widgets = models.JSONField(default=list)
    is_public = models.BooleanField(default=False)
    shared_with = models.ManyToManyField(User, blank=True, related_name='shared_dashboards')
    created_date = models.DateTimeField(auto_now_add=True)
    last_accessed = models.DateTimeField(auto_now=True)
    refresh_rate = models.IntegerField(default=60, help_text="Taux de rafraîchissement en minutes")

    class Meta:
        verbose_name = "Tableau de Bord"
        verbose_name_plural = "Tableaux de Bord"
        ordering = ['-last_accessed']

    def __str__(self):
        return f"{self.dashboard_name} - {self.owner.username}"


class DashboardWidget(models.Model):
    """Widgets de tableau de bord"""
    dashboard = models.ForeignKey(Dashboard, on_delete=models.CASCADE, related_name='dashboard_widgets')
    widget_type = models.CharField(max_length=30, choices=VISUALIZATION_TYPES)
    widget_title = models.CharField(max_length=200)
    data_source = models.CharField(max_length=200)
    visualization_type = models.CharField(max_length=30, choices=VISUALIZATION_TYPES)
    chart_config = models.JSONField(default=dict)
    filters = models.JSONField(default=dict)
    position = models.JSONField(default=dict, help_text="Position: {x, y, width, height}")
    size = models.CharField(max_length=20, default='medium')
    refresh_interval = models.IntegerField(default=300, help_text="en secondes")

    class Meta:
        verbose_name = "Widget"
        verbose_name_plural = "Widgets"

    def __str__(self):
        return f"{self.widget_title} - {self.dashboard.dashboard_name}"


class AnalyticsReport(models.Model):
    """Rapports analytiques"""
    report_name = models.CharField(max_length=200)
    report_type = models.CharField(max_length=100)
    generated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='analytics_reports')
    generation_date = models.DateTimeField(auto_now_add=True)
    data_parameters = models.JSONField(default=dict)
    report_file = models.FileField(upload_to='analytics/reports/', null=True, blank=True)
    is_scheduled = models.BooleanField(default=False)
    schedule_frequency = models.CharField(max_length=50, blank=True)
    last_generated = models.DateTimeField(auto_now=True)
    recipients = models.JSONField(default=list)

    class Meta:
        verbose_name = "Rapport Analytique"
        verbose_name_plural = "Rapports Analytiques"
        ordering = ['-generation_date']

    def __str__(self):
        return f"{self.report_name} - {self.generation_date.date()}"


class KPI(models.Model):
    """Indicateurs de performance clés"""
    kpi_name = models.CharField(max_length=200)
    kpi_category = models.CharField(max_length=100)
    target_value = models.DecimalField(max_digits=10, decimal_places=2)
    current_value = models.DecimalField(max_digits=10, decimal_places=2)
    previous_value = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    trend_direction = models.CharField(max_length=20, choices=[('up', 'Hausse'), ('down', 'Baisse'), ('stable', 'Stable')])
    status = models.CharField(max_length=20, choices=ALERT_THRESHOLDS)
    calculation_formula = models.TextField()
    data_source = models.CharField(max_length=200)
    update_frequency = models.CharField(max_length=50, default='daily')

    class Meta:
        verbose_name = "KPI"
        verbose_name_plural = "KPIs"

    def __str__(self):
        return f"{self.kpi_name} - {self.current_value}"


class BIAlert(models.Model):
    """Alertes Business Intelligence"""
    alert_name = models.CharField(max_length=200)
    alert_type = models.CharField(max_length=100)
    trigger_condition = models.TextField()
    threshold_value = models.DecimalField(max_digits=10, decimal_places=2)
    current_value = models.DecimalField(max_digits=10, decimal_places=2)
    severity = models.CharField(max_length=20, choices=ALERT_THRESHOLDS)
    is_triggered = models.BooleanField(default=False)
    triggered_date = models.DateTimeField(null=True, blank=True)
    acknowledged_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    acknowledged_date = models.DateTimeField(null=True, blank=True)
    resolution_status = models.CharField(max_length=50, default='open')

    class Meta:
        verbose_name = "Alerte BI"
        verbose_name_plural = "Alertes BI"
        ordering = ['-triggered_date']

    def __str__(self):
        return f"{self.alert_name} - {self.get_severity_display()}"


class AnalyticsDataset(models.Model):
    """Jeux de données analytiques"""
    dataset_name = models.CharField(max_length=200)
    data_source = models.CharField(max_length=200)
    extraction_query = models.TextField()
    last_refresh = models.DateTimeField(auto_now=True)
    data_freshness = models.CharField(max_length=50)
    row_count = models.IntegerField(default=0)
    columns_metadata = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    update_schedule = models.CharField(max_length=100, blank=True)

    class Meta:
        verbose_name = "Dataset Analytique"
        verbose_name_plural = "Datasets Analytiques"

    def __str__(self):
        return self.dataset_name
