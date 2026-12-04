export interface CategoryMeta {
  h1: string;
  title: string;
  description: string;
  intro: string;
}

const CORE_CATEGORY_META: Record<string, CategoryMeta> = {
  'qadin-geyimleri': {
    h1: 'Qadın Geyimləri',
    title: 'Qadın Geyimləri — Bakı Butikləri və Qiymətlər',
    description: 'Bakı və Azərbaycanın yerli butiklərindən qadın geyimləri. Gündəlik, ofis və ziyafət modellərini müqayisə edin, satıcıya birbaşa WhatsApp-da yazın.',
    intro: 'Yerli butiklərin və müstəqil geyim mağazalarının təqdim etdiyi qadın geyim kolleksiyalarını kəşf edin. Gündəlik tərzdən klassik ofis və ziyafət geyimlərinə qədər müxtəlif ölçüləri bir yerdə incələyin və satıcı ilə birbaşa WhatsApp-da dəqiqləşdirin.',
  },
  'kisi-geyimleri': {
    h1: 'Kişi Geyimləri',
    title: 'Kişi Geyimləri — Mağazalar və Qiymətlər',
    description: 'AzCloth-da kişi geyimləri: kostyumlar, köynəklər və gündəlik modellər. Yerli mağazaların qiymətlərinə baxın və WhatsApp-da mağazaya yazın.',
    intro: 'Azərbaycandakı seçilmiş mağazaların kişi geyim modelləri bir kataloqda toplanıb. Klassik kostyum, köynək və gündəlik geyim variantlarını ölçü və qiymətə görə nəzərdən keçirib mağaza ilə birbaşa əlaqə saxlayın.',
  },
  'donlar': {
    h1: 'Donlar',
    title: 'Qadın Donları — Modellər və Qiymətlər',
    description: 'Yerli butiklərdən gündəlik, kətan, ipək və klassik qadın donları. Qiymət və ölçüləri incələyin, mağazaya WhatsApp-da yazın.',
    intro: 'Gündəlik rahatlıqdan xüsusi görüşlərə qədər fərqli kəsim və parçalarda qadın donlarını kəşf edin. Hər modelin mövcud ölçülərini və qiymətini görüb birbaşa satıcı mağaza ilə WhatsApp-da danışa bilərsiniz.',
  },
  'ziyafet-donlari': {
    h1: 'Ziyafət Donları',
    title: 'Ziyafət Donları — Bakı Butikləri və Qiymətlər',
    description: 'Toy, nişan və xüsusi tədbirlər üçün yerli butiklərin ziyafət donları. Kolleksiyaya baxın və satıcı ilə WhatsApp-da əlaqə saxlayın.',
    intro: 'Xüsusi tədbirlər, nişan və axşam mərasimləri üçün yerli butik və atelyelərin təqdim etdiyi ziyafət donlarını incələyin. Ölçü uyğunluğu və əlavə detallar üçün birbaşa mağaza ilə WhatsApp üzərindən əlaqə qurun.',
  },
  'kostyumlar': {
    h1: 'Kostyumlar',
    title: 'Kostyumlar — Klassik və Gündəlik Modellər',
    description: 'Yerli geyim mağazalarından qadın və kişi kostyumları. Parça, ölçü və qiymətlərə baxın, birbaşa satıcıya WhatsApp-da yazın.',
    intro: 'İş mühiti və rəsmi görüşlər üçün klassik kəsimli, eləcə də gündəlik tərzə uyğun kostyum kolleksiyalarını bir arada görün. Mövcud ölçüləri yoxladıqdan sonra mağaza ilə birbaşa əlaqə saxlaya bilərsiniz.',
  },
  'koynekler': {
    h1: 'Köynəklər',
    title: 'Köynəklər — Kətan, Pambıq və Klassik Modellər',
    description: 'Yerli mağazalardan kişi və qadın köynəkləri. Kətan, pambıq və klassik modellərin qiymətlərini incələyin, WhatsApp ilə əlaqə saxlayın.',
    intro: 'Gündəlik və ofis üslubuna uyğun kətan, pambıq və klassik köynəkləri yerli mağazaların kataloqundan seçin. Bəyəndiyiniz məhsulun rəng və ölçüsünü seçib satıcıya birbaşa mesaj göndərin.',
  },
  'tebii-ketan': {
    h1: 'Təbii Kətan Geyimlər',
    title: 'Təbii Kətan Geyimlər — Yerli Butiklər',
    description: 'Nəfəsalan təbii kətan köynək, don və şalvar modelləri yerli butiklərdə. Qiymət və ölçüləri görüb WhatsApp-da mağazaya yazın.',
    intro: 'Təbii kətan parçasından hazırlanmış köynək, don və yay dəstlərini AzCloth mağazalarında kəşf edin. Mövcud stok və ölçü məlumatını yoxlayıb satıcı ilə birbaşa WhatsApp-da əlaqə saxlayın.',
  },
  'ust-geyimleri': {
    h1: 'Üst Geyimləri',
    title: 'Üst Geyimləri — Trençkot, Palto və Gödəkçələr',
    description: 'Payız və qış mövsümü üçün trençkot, palto və gödəkçə modelləri. Yerli mağazaların qiymətlərinə baxın, WhatsApp-da yazın.',
    intro: 'Mövsümə uyğun trençkot, palto, pencək və gödəkçə modellərini seçilmiş mağazalardan bir səhifədə incələyin. Material və ölçü suallarınız üçün satıcı ilə birbaşa WhatsApp-da əlaqə saxlayın.',
  },
  'salvar-ve-cinsler': {
    h1: 'Şalvar və Cinslər',
    title: 'Şalvar və Cinslər — Modellər və Qiymətlər',
    description: 'Yerli mağazalardan klassik şalvar və gündəlik cins modelləri. Ölçü və qiymətləri müqayisə edin, WhatsApp ilə əlaqə saxlayın.',
    intro: 'Klassik ofis şalvarlarından gündəlik cinslərə qədər fərqli kəsimləri bir kataloqda nəzərdən keçirin. Uyğun ölçünü seçərək mağaza ilə birbaşa WhatsApp-da dəqiqləşdirə bilərsiniz.',
  },
  'idman-ve-gundelik': {
    h1: 'İdman və Gündəlik Geyimlər',
    title: 'İdman və Gündəlik Geyimlər — Yerli Mağazalar',
    description: 'Rahat gündəlik və idman tərzində geyim dəstləri yerli mağazalarda. Modellərə baxın və WhatsApp-da satıcıya yazın.',
    intro: 'Hərəkət rahatlığı verən gündəlik dəstlər, svitşotlar və idman tərzində geyimləri yerli mağazaların kolleksiyasından seçin. Qiymət və ölçü məlumatı üçün birbaşa satıcıya yazın.',
  },
  'ayaqqabi-ve-cantalar': {
    h1: 'Ayaqqabı və Çantalar',
    title: 'Ayaqqabı və Çantalar — Mağazalar və Qiymətlər',
    description: 'Yerli mağaza və butiklərdən ayaqqabı və çanta modelləri. Şəkillərə və qiymətlərə baxın, WhatsApp-da əlaqə saxlayın.',
    intro: 'Geyim tərzinizi tamamlayacaq ayaqqabı və çanta seçimlərini AzCloth mağazalarında araşdırın. Məhsul detallarını görüb birbaşa satıcı ilə WhatsApp üzərindən əlaqə saxlaya bilərsiniz.',
  },
  'aksesuarlar': {
    h1: 'Aksesuarlar',
    title: 'Geyim Aksesuarları — Şərf, Kəmər və Detallar',
    description: 'Yerli butiklərin təqdim etdiyi şərf, kəmər və moda aksesuarları. Qiymətləri yoxlayın, WhatsApp-da mağazaya yazın.',
    intro: 'Gündəlik və ziyafət geyimlərini tamamlayan aksessuar modellərini yerli mağazalardan kəşf edin. Stok və çatdırılma şərtlərini satıcı ilə birbaşa WhatsApp-da dəqiqləşdirin.',
  },
};

export const getCategoryMeta = (slug: string, name?: string): CategoryMeta => {
  if (CORE_CATEGORY_META[slug]) {
    return CORE_CATEGORY_META[slug];
  }
  const displayName = (name || slug.replace(/-/g, ' ')).trim();
  const lower = displayName.toLowerCase();
  return {
    h1: displayName,
    title: `${displayName} — Yerli Mağazalar və Qiymətlər`,
    description: `AzCloth-da yerli butik və mağazaların ${lower} kolleksiyası. Ölçü, rəng və qiymətlərə baxın, satıcı ilə birbaşa WhatsApp-da əlaqə saxlayın.`,
    intro: `Azərbaycandakı seçilmiş geyim mağazalarının ${lower} modellərini bir səhifədə kəşf edin. Bəyəndiyiniz məhsulun ölçü və qiymətini yoxlayıb birbaşa mağaza ilə WhatsApp üzərindən əlaqə saxlaya bilərsiniz.`,
  };
};
