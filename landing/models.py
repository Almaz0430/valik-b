from django.db import models

class Photo(models.Model):
    image = models.ImageField(upload_to='photo/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        verbose_name = 'Фотография'
        verbose_name_plural = 'Фотография'

    def __str__(self):
        return str(self.created_at)
    
class Project(models.Model):
    logo = models.ImageField(upload_to='project/', null=True, blank=True, verbose_name='Логотип')
    name = models.CharField(max_length=255, verbose_name='Название')
    image = models.ManyToManyField(Photo, verbose_name='Фотографии')
    video = models.URLField(max_length=255, null=True, blank=True, verbose_name='Видео ссылка')

    class Meta:
        verbose_name = 'Проекты'
        verbose_name_plural = 'Проекты'

    def __str__(self):
        return self.name

class Mission(models.Model):
    number = models.IntegerField(null=True, blank=True, verbose_name='Номер')
    description = models.CharField(max_length=255, blank=True, verbose_name='Описание')
    description_kaz = models.CharField(max_length=255, blank=True, verbose_name='Описание (казахский)')

    class Meta:
        verbose_name = 'Миссия'
        verbose_name_plural = 'Миссия'
    
    def __str__(self):
        return self.description

class Advantages(models.Model):
    logo = models.ImageField(upload_to='advantages/', null=True, blank=True, verbose_name='Логотип')
    description = models.CharField(max_length=255, verbose_name='Описание')
    description_kaz = models.CharField(max_length=255, blank=True, verbose_name='Описание (казахский)')

    class Meta:
        verbose_name = 'Приемущества'
        verbose_name_plural = 'Приемущества'

    def __str__(self):
        return self.description
    
class Lending(models.Model):
    title = models.CharField(max_length=255, null=True, verbose_name='Заголовок')
    title_kaz = models.CharField(max_length=255, null=True, verbose_name='Заголовок (казахский)')
    description = models.TextField(null=True, blank=True, verbose_name='Описание')
    description_kaz = models.TextField(null=True, blank=True, verbose_name='Описание (казахский)')
    image = models.ImageField(upload_to='lending/', null=True, blank=True, verbose_name='Картинка')
    #######
    mission = models.ManyToManyField(Mission, verbose_name='Миссия')
    #######
    possibilities_title = models.TextField(null=True, blank=True, verbose_name='Возможности Заголовок')
    possibilities_description = models.TextField(null=True, blank=True, verbose_name='Возможности Описание')
    possibilities_title_kaz = models.TextField(null=True, blank=True, verbose_name='Возможности Заголовок (казахский)')
    possibilities_description_kaz = models.TextField(null=True, blank=True, verbose_name='Возможности Описание (казахский)')
    #######
    project = models.ManyToManyField(Project, verbose_name='Проекты')
    #######
    advantages = models.ManyToManyField(Advantages, verbose_name='Приемущества')

    class Meta:
        verbose_name = 'Лендинг'
        verbose_name_plural = 'Лендинг'

    def __str__(self):
        return self.title
